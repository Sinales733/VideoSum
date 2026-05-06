# Video Input Folder

Put your own local videos in this folder when you want a predictable project
path, for example:

```text
E:\myproject\VideoSum\videos\my-video.mp4
```

Supported MVP extensions:

- `.mp4`
- `.mkv`
- `.webm`
- `.mov`

Video files are ignored by `.gitignore` and should not be committed. You can
also keep videos anywhere else on disk and pass the full path to `vcsum`.

Typical command:

```powershell
python -m vcsum all .\videos\my-video.mp4 --run .\runs\my-video --codex
```

For a local preprocessing-only check:

```powershell
python -m vcsum extract .\videos\my-video.mp4 --run .\runs\my-video
```

