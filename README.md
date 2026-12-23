<img src="docs/icon.png" width="128" align="right" alt="Bloodlet's icon: a bloodshot amber eye in raw flesh, blood running down over it">

# Bloodlet

Finds the disk space your projects no longer need and deletes it when you say so. For macOS and Linux, written in
[Blood](https://blood-lang.org).

![Bloodlet showing worktrees, dependencies, build output and caches as living flesh](docs/bloodlet.jpg)

**Deleting is permanent.** Nothing goes to the Trash, and there is no undo.

## Install

On macOS or Linux, paste this into a terminal:

```
curl -fsSL https://raw.githubusercontent.com/diegopluna/bloodlet/main/install.sh | sh
```

It downloads the latest release, checks it and installs it for you, without asking for a password. Run it again to update.
You can read [the script](install.sh) first.

### macOS

You need a Mac with Apple silicon and macOS 15 or newer. The command puts Bloodlet in your Applications folder, ready to
open.

To install it by hand instead:

1. Download the `.dmg` from [the latest release](https://github.com/diegopluna/bloodlet/releases/latest) and open it.
2. Drag Bloodlet onto Applications.
3. Open Bloodlet. macOS says it was **not opened**, because it isn't signed with a paid Apple developer account.
   Click **Done**, not Move to Trash.
4. Open **System Settings › Privacy & Security**, scroll down to the message about Bloodlet and click **Open Anyway**.
   The button is there for about an hour after step 3.
5. Confirm. From then on it opens normally.

If you'd rather skip steps 3 to 5, run `xattr -dr com.apple.quarantine /Applications/Bloodlet.app` after step 2.

macOS may ask whether Bloodlet can look in Desktop, Documents and Downloads. If you say no, it leaves those folders out.

### Linux

You need x86-64 or arm64 with glibc 2.38 or newer (Ubuntu 24.04, Debian 13), git, a Vulkan driver and the usual desktop
libraries (Wayland, XCB, xkbcommon, Fontconfig, FreeType, HarfBuzz). The command puts Bloodlet in `~/.local/share/bloodlet`
and in your app menu.

To run it without installing, unpack the `.tar.gz` from [the latest release](https://github.com/diegopluna/bloodlet/releases/latest)
and start `./bloodlet` inside. Keep the `lib` and `art` folders beside it.

Some Wayland desktops, GNOME among them, show it without a title bar. Start it with `WAYLAND_DISPLAY= bloodlet` to get one.

### In a terminal

The install command also adds `bloodlet` to `~/.local/bin`:

```
bloodlet                 # scan your home folder
bloodlet ~/code          # scan one folder
bloodlet list ~/code     # print what it finds, change nothing
```

If your shell can't find it, that folder isn't in your `PATH`. On a Mac, this adds it for new terminal windows:

```
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zprofile
```

### Uninstall

Bloodlet keeps no settings or other files.

- **macOS**: move Bloodlet from Applications to the Trash, then run `rm ~/.local/bin/bloodlet` if you used the command.
- **Linux**: `rm -r ~/.local/share/bloodlet ~/.local/share/applications/bloodlet.desktop ~/.local/bin/bloodlet`

## The window

Each block is something you can remove, sized by the space it takes. Worktrees are muscle, dependencies are fat, build
output is gut and caches are rot. Picking a block drowns it in blood. Scabs are locked, with their eyes sewn shut.

All worktrees share one block. Click it to see each worktree, and click a worktree to see its dependencies and build
output, which you can pick on their own. Picking "Checked-out files" picks the whole worktree. Esc goes back up.
"Select all but worktrees" never picks a worktree or anything inside one.

The flesh is alive: a heartbeat spreads through it, faster the more you pick, and each kind moves in its own way. The
pointer is a torch, and the eyes follow it. It rests when another window is in front or after a minute alone. Everything
holds still when macOS is set to reduce motion; Linux doesn't pass that setting on.

The flesh, eyes and blood are 3D models, path-traced in Blender Cycles by the scripts in `render`. Each kind of flesh is
rendered dry and full of blood, along with its height and slope. Blood then puts every frame together live:

- `art.blood` loads the pictures
- `flesh.blood` lights them with the torch and fills them with blood, deepest folds first
- `pulse.blood` makes it beat, squirm and breathe
- `eye.blood` picks the right eyeball and lids for each eye

To render them again, use Python 3.11 with `bpy`, `numpy`, `scipy`, `scikit-image` and `pillow`, then run `render/all.sh`. It also
renders the icon and the background of the Mac disk image.

## What it finds

- **Worktrees**: every git worktree, wherever it lives.
- **Dependencies**: `node_modules`, Python environments, CocoaPods, Composer and Elixir packages.
- **Build output**: Rust `target`, `.next`, `dist`, Gradle, Swift, Zig, .NET and similar.
- **Caches**: npm, pnpm, Yarn, Bun, Cargo, Go, uv, pip, Homebrew, Playwright, Xcode and similar.

A folder needs more than the right name. `target` needs a `Cargo.toml` or `pom.xml` beside it, and names such as `dist`
or `build` are only listed when git ignores them. The rules are in `rules.blood`.

## What it won't remove

Nothing is selected when it opens, and a confirmation lists every folder before anything goes. These are locked:

- worktrees with uncommitted changes or new files, or commits that aren't on any branch or tag
- worktrees that are locked, in the middle of a merge or rebase, or have submodules
- anything with another git repository inside, except in caches that normally hold them
- anything a program is working in
- dependencies and build output that git tracks
- anything git or the system couldn't check

Each item is checked again right before it goes.

## Good to know

- Space comes back at once, except what snapshots still hold. macOS lets go of Time Machine's local ones by itself.
- Removing a worktree also takes it off git's list. Its branch and commits stay, so `git worktree add` brings the code back.
- Files that git ignores exist only on disk. When a worktree has some that you can't rebuild, such as `.env`, its row says
  "Loses .env" before you pick it.
- If part of a folder can't be deleted, the window says so, and what is left stays where it was.
- "In use" means a program has its working folder inside. A program that only has a file open there isn't noticed.
- Files linked from several places only count when every link would go. macOS file clones can't be told apart, so the
  space you get back can be less than shown.
- `~/Library` is skipped apart from known caches. Music, Movies, Videos, Pictures, apps and other disks are skipped too.
- Items under 1 MB are left out, except worktrees.

## Building

With Blood 0.0.19:

```
blood pkg fetch
blood build bloodlet.main -o bloodlet
```

On Linux, run `tools/setup-linux.sh` first (Ubuntu 24.04 or newer) and set `BLOOD_CC=$PWD/tools/clang-linux`. That wrapper
works around [a Blood bug](https://github.com/anomalyco/blood/issues/229).

`blood test` includes a run against real git repositories in a temporary folder, where it deletes for real.

`tools/package.sh` packs the result into `dist`: a disk image with the app on macOS, a `.tar.gz` on Linux. macOS needs
[uv](https://docs.astral.sh/uv/) or `dmgbuild` for that.

## Releasing

Set the version in `package.blood`, then push a tag that matches it, such as `v0.2.0`. GitHub tests, packs and installs all
three builds, then publishes them. They have no developer signature.

## Licence

[MIT](LICENSE), for the code and the art. The downloads also carry the licences of what they include, in `licenses`.
