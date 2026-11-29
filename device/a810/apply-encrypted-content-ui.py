#!/usr/bin/env python3
"""Add a private title.keys picker beside the existing prod.keys and firmware UI."""
from pathlib import Path

p = Path("upstream/android/app/src/main/java/dev/peanuts/ui/LibrarySettings.java")
if not p.is_file():
    raise SystemExit(f"Android source missing: {p}")
s = p.read_text(encoding="utf-8")

# Keep the existing prod.keys and firmware flows; title.keys belongs beside prod.keys
# because the native NSP reader loads it from that directory.
old = 'static final int REQ_MOD_FOLDER = 69, REQ_MOD_ZIP = 70;'
new = old + '\n    private static final int REQ_TITLE_KEYS = 74;'
if new not in s:
    if s.count(old) != 1:
        raise SystemExit("Could not find the stable picker request-code anchor")
    s = s.replace(old, new, 1)

old = '.setPositiveButton("Choose keys", (d, w) -> pickFile(a, REQ_KEYS, "Pick your prod.keys"))\n                .setNegativeButton("Cancel", null).show();'
new = '.setPositiveButton("Choose prod.keys", (d, w) -> pickFile(a, REQ_KEYS, "Pick your prod.keys"))\n                .setNeutralButton("Choose title.keys", (d, w) -> pickFile(a, REQ_TITLE_KEYS, "Pick your title.keys"))\n                .setNegativeButton("Cancel", null).show();'
if new not in s:
    if s.count(old) != 1:
        raise SystemExit("Could not find the existing keys picker dialog")
    s = s.replace(old, new, 1)

old = 'if (request < REQ_KEYS || request > REQ_MOD_ZIP) return false;'
new = 'if ((request < REQ_KEYS || request > REQ_MOD_ZIP) && request != REQ_TITLE_KEYS) return false;'
if new not in s:
    if s.count(old) != 1:
        raise SystemExit("Could not find the LibrarySettings request range check")
    s = s.replace(old, new, 1)

old = 'if (request == REQ_KEYS) { copyKeys(a, u); return true; }'
new = old + '\n        if (request == REQ_TITLE_KEYS) { copyTitleKeys(a, u); return true; }'
if new not in s:
    if s.count(old) != 1:
        raise SystemExit("Could not find the prod.keys result dispatch")
    s = s.replace(old, new, 1)

anchor = '    /** A picked file that is not a prod.keys the app can read: nothing changed, and a dialog says so */'
method = r'''    /** Copy the optional title.keys beside prod.keys for the native NSP reader. Never log or export key contents. */
    private static void copyTitleKeys(Activity a, Uri u) {
        File dir = PeanutsPrefs.keysFile(a).getParentFile();
        if (dir == null || (!dir.isDirectory() && !dir.mkdirs())) {
            error(a, "Could not create the app's private keys folder.");
            return;
        }
        File out = new File(dir, "title.keys");
        File tmp = new File(dir, "title.keys.tmp");
        long total = 0;
        try (InputStream in = a.getContentResolver().openInputStream(u);
             OutputStream o = new FileOutputStream(tmp)) {
            if (in == null) throw new IOException("the picker gave no file");
            byte[] buf = new byte[8192];
            int n;
            while ((n = in.read(buf)) != -1) {
                if (n == 0) continue;
                total += n;
                if (total > (1 << 20)) throw new IOException("title.keys is larger than 1 MiB");
                o.write(buf, 0, n);
            }
            if (total == 0) throw new IOException("title.keys is empty");
        } catch (IOException e) {
            tmp.delete();
            error(a, "title.keys was not imported: " + e.getMessage());
            return;
        }
        File backup = new File(dir, "title.keys.previous");
        if (backup.exists() && !backup.delete()) {
            tmp.delete();
            error(a, "Could not prepare a safe title.keys replacement.");
            return;
        }
        boolean hadOld = out.isFile();
        if (hadOld && !out.renameTo(backup)) {
            tmp.delete();
            error(a, "Could not preserve the previous title.keys.");
            return;
        }
        if (!tmp.renameTo(out)) {
            if (hadOld) backup.renameTo(out);
            tmp.delete();
            error(a, "Could not save title.keys in the app's private keys folder.");
            return;
        }
        if (backup.exists()) backup.delete();
        Toast.makeText(a, "title.keys saved privately beside prod.keys", Toast.LENGTH_LONG).show();
        Library.changed(a);
        refreshRows();
    }

'''
if method not in s:
    if s.count(anchor) != 1:
        raise SystemExit("Could not find insertion point for title.keys copy routine")
    s = s.replace(anchor, method + anchor, 1)

# Be explicit: ticket handling is package metadata, not a separate supported .tik import.
s = s.replace(
    'PUi.add(card, PUi.body(a, KEYS_FIRMWARE_GUIDANCE), 12);',
    'PUi.add(card, PUi.body(a, KEYS_FIRMWARE_GUIDANCE), 12);\n'
    '        PUi.add(card, PUi.body(a, "Encrypted NSP note: title.keys is stored beside prod.keys. Ticket data is read from the NSP; personalized console tickets are not supported by the current direct-NSP reader."), 8);',
    1
)
p.write_text(s, encoding="utf-8")

checks = {
    "title.keys picker": 'setNeutralButton("Choose title.keys"' in s,
    "private keys directory": 'PeanutsPrefs.keysFile(a).getParentFile()' in s,
    "bounded import": 'total > (1 << 20)' in s,
    "temporary atomic copy": 'title.keys.tmp' in s and 'tmp.renameTo(out)' in s,
    "ticket limitation disclosed": 'personalized console tickets are not supported' in s,
    "result routed": 'request == REQ_TITLE_KEYS' in s,
}
for name, ok in checks.items():
    if not ok:
        raise SystemExit("Verification failed: " + name)
print("Encrypted-content import UI patch applied and verified:", ", ".join(checks))
