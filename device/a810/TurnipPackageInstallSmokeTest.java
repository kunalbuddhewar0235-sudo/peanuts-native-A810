package dev.nxnative.android;

import java.io.File;
import java.io.FileInputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Installs the actual Turnip ZIP through Peanuts Native's production DriverZip class. */
public final class TurnipPackageInstallSmokeTest {
    private static String field(String json, String key) {
        String quote = Pattern.quote("\"");
        Matcher m = Pattern.compile(quote + Pattern.quote(key) + quote + "\\s*:\\s*" + quote + "((?:\\\\.|[^\"\\\\])*)" + quote).matcher(json);
        return m.find() ? m.group(1) : "";
    }

    public static void main(String[] args) throws Exception {
        File zip = new File(args[0]);
        File root = new File(args[1]);
        try (FileInputStream in = new FileInputStream(zip)) {
            File installed = DriverZip.install(root, in, "fallback", bytes -> {
                String json = new String(bytes, StandardCharsets.UTF_8);
                if (!json.trim().startsWith("{")) return null;
                return new String[] {field(json, "name"), field(json, "libraryName")};
            });
            String json = Files.readString(new File(installed, "meta.json").toPath());
            String library = field(json, "libraryName");
            File lib = new File(installed, library);
            if (!lib.isFile() || lib.length() < 64) throw new AssertionError("installed library missing or truncated");
            byte[] elf = Files.readAllBytes(lib.toPath());
            if (elf[0] != 0x7f || elf[1] != 'E' || elf[2] != 'L' || elf[3] != 'F' || elf[4] != 2 || elf[5] != 1)
                throw new AssertionError("installed driver is not little-endian ELF64");
            if (!new File(installed, "meta.json").isFile()) throw new AssertionError("meta.json missing after install");
            File[] entries = root.listFiles();
            if (entries == null || entries.length != 1 || !entries[0].equals(installed))
                throw new AssertionError("unexpected installer leftovers");
            System.out.println("Installed actual Turnip package with Peanuts Native DriverZip: " + installed.getName() + "/" + library);
        }
    }
}
