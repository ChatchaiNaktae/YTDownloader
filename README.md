# Universal Downloader Pro

A Windows desktop app for downloading **videos (MP4)**, **audio (MP3)** and **thumbnails** from YouTube, X (Twitter), Instagram, Pixiv and [many other sites](https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md).

Paste a link, choose a format and quality, and press **Download**. The app also has a download queue, a history of finished downloads, and a built-in updater that keeps the download engine working when YouTube changes things.

Built with Python, [CustomTkinter](https://github.com/TomSchimansky/CustomTkinter) and [yt-dlp](https://github.com/yt-dlp/yt-dlp).

![Download page](docs/screenshots/download.png)

## Download

**Just want to use the app?** Go to the **[Releases page](https://github.com/ChatchaiNaktae/YTDownloader/releases/latest)** and download one of these:

| File | Choose this if |
| --- | --- |
| `YTDownloader-<version>-Setup.exe` | You want it installed, with a Start menu shortcut and an uninstaller. No admin rights needed. **(Recommended)** |
| `YTDownloader-<version>-portable.exe` | You don't want to install anything. Save it anywhere and double-click it. |

Everything is included: you don't need Python, Node.js or FFmpeg.

> **"Windows protected your PC"?** The app isn't code-signed, so Windows SmartScreen may warn you the first time. Click **More info**, then **Run anyway**.

The rest of this page is for people who want to run or change the source code.

---

## Contents

- [Download](#download)
- [Features](#features)
- [Screenshots](#screenshots)
- [Quick start (run from source)](#quick-start-run-from-source)
- [How to use the app](#how-to-use-the-app)
- [Keeping downloads working](#keeping-downloads-working)
- [Build the .exe yourself](#build-the-exe-yourself)
- [Publishing a release (for the maintainer)](#publishing-a-release-for-the-maintainer)
- [Troubleshooting](#troubleshooting)
- [Where the app keeps its data](#where-the-app-keeps-its-data)
- [Project structure](#project-structure)
- [Disclaimer](#disclaimer)
- [License](#license)

---

## Features

- **Video, audio or thumbnail:** save as MP4, convert to MP3, or grab just the video's thumbnail (YouTube only).
- **Pick the quality:** the quality menu lists the resolutions the video really has (for example 2160p, 1080p, 720p). MP3 can be 128, 192 or 320 kbps.
- **Live preview:** see the thumbnail, title, channel and length before you download.
- **Download queue:** add several links. They download one after another, each with its own progress bar, size, speed and time left. You can cancel or retry any of them.
- **History:** every finished download is listed, with buttons to open the file or its folder.
- **Remembers your choices:** save folder, format and quality are kept between sessions.
- **Clipboard detection:** copy a link anywhere, switch back to the app, and it is filled in for you.
- **Open from the website:** paste a link on [the app's website](https://downloader.madebychai.workers.dev) and it opens here, ready for you to choose a format. Needs the installer version. Nothing downloads until you press Download.
- **Dark and light themes:** dark by default, with Light and System options.
- **Engine updater:** checks for a newer yt-dlp when the app starts and installs it without rebuilding the app.

## Screenshots

| Queue | History |
| --- | --- |
| ![Queue page](docs/screenshots/queue.png) | ![History page](docs/screenshots/history.png) |

| Settings | Light theme |
| --- | --- |
| ![Settings page](docs/screenshots/settings.png) | ![Light theme](docs/screenshots/download-light.png) |

---

## Quick start (run from source)

### 1. What you need

| Tool | Why it's needed | Get it |
| --- | --- | --- |
| **Windows 10 or 11** | The app uses Windows fonts and Windows Explorer for "open folder". | |
| **Python 3.10 or newer** | Runs the app. Tick **"Add python.exe to PATH"** in the installer. | [python.org/downloads](https://www.python.org/downloads/) |
| **Git** | Downloads this repository. You can also use **Code → Download ZIP** on GitHub. | [git-scm.com](https://git-scm.com/download/win) |
| **Node.js** (LTS) | YouTube makes downloaders solve a JavaScript puzzle before it sends the video. Without a JavaScript engine many YouTube downloads fail with **HTTP Error 403**. Instead of Node.js you can also use QuickJS, see [step 5](#5-add-ffmpeg-and-optionally-quickjs). | [nodejs.org](https://nodejs.org/) |
| **FFmpeg** (`ffmpeg.exe` and `ffprobe.exe`) | Joins the video and audio together and converts audio to MP3. | [gyan.dev FFmpeg builds](https://www.gyan.dev/ffmpeg/builds/) |

### 2. Get the code

Open **PowerShell** and run:

```powershell
git clone https://github.com/ChatchaiNaktae/YTDownloader.git
cd YTDownloader
```

### 3. (Optional) Create a virtual environment

This keeps the project's libraries separate from the rest of your computer.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell says running scripts is disabled, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then try again.

### 4. Install the Python libraries

```powershell
py -m pip install "yt-dlp[default]" customtkinter Pillow requests
```

`yt-dlp[default]` also installs `yt-dlp-ejs`, the JavaScript challenge solver YouTube needs. Plain `yt-dlp` does not include it.

### 5. Add FFmpeg (and optionally QuickJS)

FFmpeg is not stored in this repository (the files are too big), so you need to add it yourself:

1. Download **ffmpeg-release-essentials.zip** from [gyan.dev](https://www.gyan.dev/ffmpeg/builds/).
2. Open the zip and go into its `bin` folder.
3. Copy **`ffmpeg.exe`** and **`ffprobe.exe`** into the project folder, next to `main.py`.

Your folder should look like this:

```
YTDownloader/
├── main.py
├── ffmpeg.exe     ← you add this
├── ffprobe.exe    ← you add this
├── qjs.exe        ← optional, see below
├── icon.ico
└── ...
```

**Optional: QuickJS.** If you don't want to install Node.js, download `qjs-windows-x86_64.exe` from the [QuickJS-ng releases](https://github.com/quickjs-ng/quickjs/releases), rename it to **`qjs.exe`** and put it next to `main.py`. The app uses it automatically when Node.js isn't installed. Release builds already include it.

### 6. Run the app

```powershell
py main.py
```

---

## How to use the app

### Download a video or song

1. Copy a link from your browser, for example `https://www.youtube.com/watch?v=...`
2. In the app, click **Paste**, or just switch back to the app: it fills in copied links by itself.
3. Wait a moment for the preview (thumbnail, title and length).
4. Choose a **Format**:
   - **Video MP4:** video with sound.
   - **Audio MP3:** sound only, for music.
   - **Thumbnail:** the video's cover image (YouTube links only).
5. Choose a **Quality**. **Best** picks the highest available.
6. (Optional) Type a **File name**. Leave it empty to use the video's title.
7. Check **Save to**, and click **Change** to pick another folder.
8. Click:
   - **Download** to start right away, or
   - **Add to Queue** to keep adding more links first.

### Queue page

Shows everything you have started. For each item you see its progress, size, speed and time left.

| Button | What it does |
| --- | --- |
| ✕ (while downloading) | Cancel the download and delete the half-finished file |
| Open | Open the finished file |
| Folder | Show the file in Windows Explorer |
| Retry | Try a failed or cancelled download again |
| Delete | Remove the item from the list (the file stays on disk) |
| **Clear finished** | Remove all completed, failed and cancelled items from the list |

### History page

Lists your finished downloads, newest first (up to the last 200). If you moved or deleted a file, it says **File moved or deleted**. **Clear all** only clears the list. Your files are not deleted.

### Settings page

| Setting | What it changes |
| --- | --- |
| Theme | Dark, Light, or follow Windows (System) |
| Save folder | Where downloads go |
| Default format | Which format is selected when the app opens |
| Video quality | The highest resolution to download. If a video doesn't have it, the next lower one is used. |
| MP3 quality | Audio bitrate for MP3 downloads |
| Detect copied links | Turn the automatic clipboard paste on or off |
| Update Engine | Check for a newer yt-dlp right now |

---

## Keeping downloads working

YouTube changes how it protects videos quite often. When that happens, downloads start to fail until [yt-dlp](https://github.com/yt-dlp/yt-dlp) releases a fix, which usually takes a few days.

You don't need to rebuild the app to get those fixes:

- **Automatic:** a few seconds after the app opens, it checks [PyPI](https://pypi.org/project/yt-dlp/) for a newer yt-dlp. If it finds one, it downloads it in the background and tells you to restart.
- **Manual:** go to **Settings → Download engine → Update Engine**.
- After an update, the sidebar shows something like `yt-dlp 2027.01.05 (updated)`.

Some details:

- Updates are saved in `%LOCALAPPDATA%\YTDownloader\engine`, not inside the app. Each download is checked against the SHA-256 checksum published on PyPI.
- If an updated version fails to load, the app goes back to its built-in yt-dlp and skips that version in future automatic checks.
- **Running from source?** You can also update with `py -m pip install -U "yt-dlp[default]"`.

---

## Build the .exe yourself

This makes a single `.exe` file you can run or share, with no Python needed on the other computer.

> Only need the app? Download it from [Releases](https://github.com/ChatchaiNaktae/YTDownloader/releases/latest) instead. Building is for when you changed the code.

1. Finish the [Quick start](#quick-start-run-from-source) first. `ffmpeg.exe`, `ffprobe.exe` and `qjs.exe` must be in the project folder, because they are packed into the `.exe`.
2. Install PyInstaller:

   ```powershell
   py -m pip install pyinstaller
   ```

3. Build:

   ```powershell
   py -m PyInstaller --noconfirm --onefile --windowed --name YTDownloader --icon icon.ico --add-data "icon.ico;." --add-data "ffmpeg.exe;." --add-data "ffprobe.exe;." --add-data "qjs.exe;." --collect-data yt_dlp_ejs --copy-metadata yt-dlp main.py
   ```

   No `qjs.exe`? Remove `--add-data "qjs.exe;."` from the command. The `.exe` then needs Node.js installed on the computer that runs it.

4. The app is created at **`dist\YTDownloader.exe`**.

What the build options do:

| Option | Why |
| --- | --- |
| `--onefile --windowed` | One `.exe` file, with no black console window |
| `--add-data "...;."` | Packs the icon, `ffmpeg.exe`, `ffprobe.exe` and `qjs.exe` into the app |
| `--collect-data yt_dlp_ejs` | Packs the YouTube JavaScript challenge solver |
| `--copy-metadata yt-dlp` | Lets the engine updater know which yt-dlp version is built in |

> The first launch of a one-file `.exe` takes a few seconds, because it unpacks itself to a temporary folder.

---

## Publishing a release (for the maintainer)

Releases are built automatically by GitHub Actions ([`.github/workflows/release.yml`](.github/workflows/release.yml)). You don't build anything on your own computer.

1. Commit and push your changes to `main`.
2. Create and push a version tag:

   ```powershell
   git tag v1.2.0
   ```

   ```powershell
   git push origin v1.2.0
   ```

3. Open the **Actions** tab on GitHub to watch the build. It takes about 10 minutes.
4. When it finishes, the new release appears on the **Releases** page with:
   - `YTDownloader-1.2.0-Setup.exe` (installer, made with [Inno Setup](https://jrsoftware.org/isinfo.php) from [`installer/YTDownloader.iss`](installer/YTDownloader.iss))
   - `YTDownloader-1.2.0-portable.exe`
   - `SHA256SUMS.txt`

What the workflow does:

- Uses the version from the tag (for example `v1.2.0` → `1.2.0`) and shows it in the app's sidebar and Settings.
- Installs the latest yt-dlp, downloads FFmpeg and QuickJS, and checks their SHA-256 checksums.
- Builds both files, checks that the app starts, and writes the release notes.

Tips:

- A tag with a dash, such as `v1.2.0-beta.1`, is published as a **pre-release**.
- **Every push to `main` runs a test build automatically.** Nothing is published: the Setup.exe and portable exe are attached to that run under **Artifacts** for 14 days, named like `YTDownloader-1.1.0-dev.12`. Pushes that only change `.md` files, `docs/` or `website/` are skipped, and a newer push cancels an older test build that is still running.
- You can also start a test build by hand: **Actions → Build and Release → Run workflow**.
- If a build fails, fix the problem, then delete and re-push the tag:

  ```powershell
  git tag -d v1.2.0
  ```

  ```powershell
  git push origin :refs/tags/v1.2.0
  ```

  ```powershell
  git tag v1.2.0
  ```

  ```powershell
  git push origin v1.2.0
  ```

---

## Troubleshooting

| Problem | What to do |
| --- | --- |
| **`HTTP Error 403: Forbidden`** | 1) If you run from source, install [Node.js](https://nodejs.org/) or add `qjs.exe` (see [step 5](#5-add-ffmpeg-and-optionally-quickjs)) and restart the app. 2) Click **Settings → Update Engine**. 3) If it still fails, YouTube probably changed something very recently. Wait a day or two for a yt-dlp fix, then update again. |
| **Error mentioning `ffmpeg` / `ffprobe`**, or MP3 conversion fails | `ffmpeg.exe` and `ffprobe.exe` are missing from the project folder. See [Add FFmpeg](#5-add-ffmpeg-and-optionally-quickjs). |
| **"Couldn't load a preview"** | The video may be private, age-restricted, members-only or region-locked, or the site isn't supported. You can still press Download to try. |
| **`ModuleNotFoundError: No module named 'yt_dlp'`** (or `customtkinter`) | The libraries were installed into a different Python. Run step 4 again with the same `py` command you use to start the app. |
| **The quality you chose isn't in the list** | That video isn't available in that resolution. The list only shows what the video really has. |
| **Thumbnail option shows an error** | Thumbnail-only download works with YouTube links only. |
| **A download stays on "Waiting"** | The queue downloads one item at a time. It starts when the one before it finishes. |

---

## Where the app keeps its data

Everything is stored in **`%LOCALAPPDATA%\YTDownloader`**. Paste that into the Explorer address bar to open it.

| File / folder | Contents |
| --- | --- |
| `settings.json` | Theme, save folder, default format and quality |
| `history.json` | Your download history |
| `engine\` | Updated copies of yt-dlp |

Delete this folder to reset the app to its defaults. Your downloaded files are not affected.

---

## Project structure

```
YTDownloader/
├── main.py               # Starts the app (picks the yt-dlp version first)
├── updater.py            # Checks PyPI and installs newer yt-dlp versions
├── core/
│   ├── downloader.py     # Talks to yt-dlp: preview info, downloads, the queue, HTTP 403 fixes
│   ├── storage.py        # Saves settings and history as JSON
│   ├── weblink.py        # Receives links from the website (ytdownloader: links)
│   └── version.py        # App version (set from the tag when a release is built)
├── ui/
│   ├── app.py            # Main window and sidebar
│   ├── theme.py          # Colors, fonts and icons
│   ├── download_page.py
│   ├── queue_page.py
│   ├── history_page.py
│   └── settings_page.py
├── installer/
│   └── YTDownloader.iss  # Inno Setup script for the Setup.exe installer
├── .github/workflows/
│   └── release.yml       # Builds and publishes releases when a version tag is pushed
├── docs/screenshots/     # Images used in this README
└── icon.ico
```

---

## Disclaimer

This tool is for downloading content you have the right to download, such as your own uploads, public-domain or Creative Commons videos, or content the owner allows you to save. Respect copyright and each website's terms of service.

## License

The code is released under the [MIT License](LICENSE). Third-party parts keep their own licenses:

- The release files include FFmpeg (GPL v3), QuickJS-ng (MIT), yt-dlp and other Python libraries.
- The website uses the [Anuphan](https://github.com/cadsondemak/Anuphan) font ([SIL Open Font License 1.1](website/public/assets/fonts/OFL.txt)).
- The *Big Buck Bunny* images are © Blender Foundation, [CC BY 3.0](https://creativecommons.org/licenses/by/3.0/).

---

Made by **Chai** · Powered by [yt-dlp](https://github.com/yt-dlp/yt-dlp) and [FFmpeg](https://ffmpeg.org/)
