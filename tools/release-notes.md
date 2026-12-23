**Deleting is permanent.** Nothing goes to the Trash, and there is no undo.

These builds aren't signed. On a Mac, clear the download mark after unpacking, or macOS won't open it:

```
xattr -dr com.apple.quarantine bloodlet-*/
```

- **macOS**: Apple silicon, macOS 15 or newer
- **Linux**: x86-64 or arm64, glibc 2.38 or newer (Ubuntu 24.04, Debian 13), with a Vulkan driver

Keep the `art` folder (and `lib` on Linux) beside the program.
