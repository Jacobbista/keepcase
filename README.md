<p align="center">
  <img src="docs/images/banner.png" alt="Keepcase. Turn a film into a Blu-ray with a menu.">
</p>

<p align="center">
  The easy way to make a Blu-ray with a menu on Windows. Free and open source.
</p>

<p align="center">
  <a href="https://github.com/Jacobbista/keepcase/releases/latest"><b>Download</b></a> &nbsp;|&nbsp;
  <a href="docs/HOW-IT-WORKS.md">How it works</a>
</p>

![The menu step: the menu on the left, title and lettering on the right](docs/images/menu.png)

Drop in a film and the menu is ready. Change what you like, try it with the remote on screen, burn the disc.

![The eight menu styles](docs/images/styles.jpg)

Chapters, audio tracks and subtitles come from your file. You can add extra videos, moving backgrounds, music and your own pictures. Discs are 1080p. No burner? Save an ISO.

To look around first, open the sample film on the first page. In English, Italian, Spanish, French, German and Portuguese.

## Install

Get the installer or the `-windows.zip` from [Releases](https://github.com/Jacobbista/keepcase/releases/latest). Windows 10 or 11, 64-bit, with about 50 GB free for a full film.

The program is not signed, so Windows may show a warning: choose **More info**, then **Run anyway**.

> [!NOTE]
> Keepcase is in beta. Use a rewritable disc (BD-RE) and **Quick test** the first time: it burns only 5 minutes.
> A quick test disc (25 GB BD-RE, ASUS SBW-06D5H-U burner) has played on a PlayStation 5. A full-length film has not been tried yet. TV series, DVD and 4K are not supported yet. Copy-protected discs cannot be used.

## Build

```
python3 app/build.py
```

Needs Python 3.11 or later, on Windows or Linux. The result is in `dist/`.

## Licence

[GPL-3.0-or-later](LICENSE), except the author's mark in `app/assets/author.svg`. [Third-party notices](app/THIRD-PARTY.txt).
