#ifndef A810_RUNTIME_VK_MEMORY_H
#define A810_RUNTIME_VK_MEMORY_H
#include "a810_runtime_memory_policy.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <pthread.h>

/* Installed over the Vulkan device dispatch table. Tracks every VkDeviceMemory
 * allocation made through this replay, not just placed guest pools. */
typedef struct a810_vk_mem_node {
    VkDeviceMemory memory;
    uint64_t bytes;
    struct a810_vk_mem_node *next;
} a810_vk_mem_node;

static PFN_vkAllocateMemory a810_vk_allocate_original;
static PFN_vkFreeMemory a810_vk_free_original;
static pthread_mutex_t a810_vk_mem_mutex = PTHREAD_MUTEX_INITIALIZER;
static a810_vk_mem_node *a810_vk_mem_allocations;
static uint64_t a810_vk_mem_live_bytes;
static uint64_t a810_vk_mem_pending_bytes;

static uint64_t a810_vk_env_mb(const char *name, uint64_t fallback) {
    const char *v = getenv(name);
    if (!v || !*v) return fallback;
    char *end = NULL;
    unsigned long long n = strtoull(v, &end, 10);
    if (end == v || *end || n > UINT64_MAX / (1024ULL * 1024ULL)) return fallback;
    return a810_runtime_bytes_or_default((uint64_t)n * 1024ULL * 1024ULL, fallback);
}

static int a810_vk_read_kb(const char *path, const char *key, uint64_t *bytes) {
    FILE *f = fopen(path, "re");
    if (!f) return 0;
    char line[256];
    int found = 0;
    while (fgets(line, sizeof line, f)) {
        if (strncmp(line, key, strlen(key)) != 0) continue;
        char *p = line + strlen(key);
        while (*p == ' ' || *p == '\t') ++p;
        char *end = NULL;
        unsigned long long kb = strtoull(p, &end, 10);
        if (end == p || kb > UINT64_MAX / 1024ULL) break;
        *bytes = (uint64_t)kb * 1024ULL;
        found = 1;
        break;
    }
    fclose(f);
    return found;
}

static int a810_vk_mem_reserve(uint64_t bytes, int *reason) {
    uint64_t rss = 0, available = 0;
    int rss_ok = a810_vk_read_kb("/proc/self/status", "VmRSS:", &rss);
    int avail_ok = a810_vk_read_kb("/proc/meminfo", "MemAvailable:", &available);
    uint64_t process_cap = a810_vk_env_mb("DM_VK_RUNTIME_CAP_MB", 4096);
    uint64_t vulkan_cap = a810_vk_env_mb("DM_VK_RUNTIME_VK_CAP_MB", 4096);
    uint64_t reserve = a810_vk_env_mb("DM_VK_RUNTIME_RESERVE_MB", 1024);

    pthread_mutex_lock(&a810_vk_mem_mutex);
    int r = a810_runtime_mem_can_admit(
        rss, rss_ok, available, avail_ok,
        a810_vk_mem_live_bytes, a810_vk_mem_pending_bytes,
        bytes, process_cap, vulkan_cap, reserve);
    if (r == A810_MEM_ADMIT_OK) {
        if (UINT64_MAX - a810_vk_mem_pending_bytes < bytes)
            r = A810_MEM_ADMIT_OVERFLOW;
        else
            a810_vk_mem_pending_bytes += bytes;
    }
    pthread_mutex_unlock(&a810_vk_mem_mutex);
    if (reason) *reason = r;
    return r == A810_MEM_ADMIT_OK;
}

static void a810_vk_mem_cancel(uint64_t bytes) {
    pthread_mutex_lock(&a810_vk_mem_mutex);
    a810_vk_mem_pending_bytes = bytes > a810_vk_mem_pending_bytes
        ? 0 : a810_vk_mem_pending_bytes - bytes;
    pthread_mutex_unlock(&a810_vk_mem_mutex);
}

static void a810_vk_mem_commit(uint64_t bytes, a810_vk_mem_node *node) {
    pthread_mutex_lock(&a810_vk_mem_mutex);
    a810_vk_mem_pending_bytes = bytes > a810_vk_mem_pending_bytes
        ? 0 : a810_vk_mem_pending_bytes - bytes;
    if (UINT64_MAX - a810_vk_mem_live_bytes < bytes)
        a810_vk_mem_live_bytes = UINT64_MAX;
    else
        a810_vk_mem_live_bytes += bytes;
    node->next = a810_vk_mem_allocations;
    a810_vk_mem_allocations = node;
    pthread_mutex_unlock(&a810_vk_mem_mutex);
}

static VkResult VKAPI_PTR a810_vk_allocate_memory(
    VkDevice device, const VkMemoryAllocateInfo *info,
    const VkAllocationCallbacks *callbacks, VkDeviceMemory *memory) {
    if (!a810_vk_allocate_original || !info || !memory)
        return VK_ERROR_INITIALIZATION_FAILED;
    uint64_t bytes = (uint64_t)info->allocationSize;
    int reason = A810_MEM_ADMIT_OK;
    if (!a810_vk_mem_reserve(bytes, &reason)) {
        VRED("runtime memory governor rejected Vulkan allocation of %llu MiB (reason %d; process cap %llu MiB, Vulkan cap %llu MiB, Android reserve %llu MiB)",
             (unsigned long long)(bytes >> 20), reason,
             (unsigned long long)(a810_vk_env_mb("DM_VK_RUNTIME_CAP_MB", 4096) >> 20),
             (unsigned long long)(a810_vk_env_mb("DM_VK_RUNTIME_VK_CAP_MB", 4096) >> 20),
             (unsigned long long)(a810_vk_env_mb("DM_VK_RUNTIME_RESERVE_MB", 1024) >> 20));
        return VK_ERROR_OUT_OF_DEVICE_MEMORY;
    }
    VkResult result = a810_vk_allocate_original(device, info, callbacks, memory);
    if (result != VK_SUCCESS) {
        a810_vk_mem_cancel(bytes);
        return result;
    }
    a810_vk_mem_node *node = (a810_vk_mem_node *)malloc(sizeof *node);
    if (!node) {
        a810_vk_free_original(device, *memory, callbacks);
        a810_vk_mem_cancel(bytes);
        return VK_ERROR_OUT_OF_HOST_MEMORY;
    }
    node->memory = *memory;
    node->bytes = bytes;
    a810_vk_mem_commit(bytes, node);
    return VK_SUCCESS;
}

static void VKAPI_PTR a810_vk_free_memory(
    VkDevice device, VkDeviceMemory memory,
    const VkAllocationCallbacks *callbacks) {
    if (a810_vk_free_original)
        a810_vk_free_original(device, memory, callbacks);
    if (!memory) return;
    pthread_mutex_lock(&a810_vk_mem_mutex);
    a810_vk_mem_node **link = &a810_vk_mem_allocations;
    while (*link && (*link)->memory != memory) link = &(*link)->next;
    a810_vk_mem_node *node = *link;
    if (node) {
        *link = node->next;
        a810_vk_mem_live_bytes = node->bytes > a810_vk_mem_live_bytes
            ? 0 : a810_vk_mem_live_bytes - node->bytes;
    }
    pthread_mutex_unlock(&a810_vk_mem_mutex);
    free(node);
}

static void a810_vk_mem_install(vka_fns *dispatch) {
    if (!dispatch || !dispatch->vkAllocateMemory || !dispatch->vkFreeMemory) return;
    a810_vk_allocate_original = dispatch->vkAllocateMemory;
    a810_vk_free_original = dispatch->vkFreeMemory;
    dispatch->vkAllocateMemory = a810_vk_allocate_memory;
    dispatch->vkFreeMemory = a810_vk_free_memory;
    VLOG("A810 runtime memory governor: Vulkan allocation/free dispatch hooked; process cap=%llu MiB, Vulkan cap=%llu MiB, Android reserve=%llu MiB",
         (unsigned long long)(a810_vk_env_mb("DM_VK_RUNTIME_CAP_MB", 4096) >> 20),
         (unsigned long long)(a810_vk_env_mb("DM_VK_RUNTIME_VK_CAP_MB", 4096) >> 20),
         (unsigned long long)(a810_vk_env_mb("DM_VK_RUNTIME_RESERVE_MB", 1024) >> 20));
}
#endif
