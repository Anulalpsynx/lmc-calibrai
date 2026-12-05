# click-task-factory demo video kit

Built for **video-gen-by-muhsin** (Muhsin's video skill, https://github.com/Muhsin-V/gen-video-skill).
About 2:45, 15 scenes. The skill renders with **PowerPoint on Windows**, so run this on a Windows PC.

## Needs
- Windows 10/11 with PowerPoint desktop (Microsoft 365 or 2019+)
- Python 3.10+ with numpy and pillow: `pip install numpy pillow`
- Optional, for the natural voice: an Azure Speech key (`AZURE_SPEECH_KEY` + `AZURE_SPEECH_REGION`).
  Without it the skill uses the built-in Windows voice (draft quality).

## Steps (PowerShell)
1. Install the skill: unzip `video-gen-skill-by-muhsin_v2.zip` from the repo above into
   `%USERPROFILE%\.claude\skills\` (you get `...\skills\video-gen-by-muhsin\SKILL.md`).
2. Unzip this kit, for example to `C:\click-demo`, and open PowerShell there.
3. Check the setup:
   `powershell -ExecutionPolicy Bypass -File $env:USERPROFILE\.claude\skills\video-gen-by-muhsin\scripts\check_env.ps1 -Config video.config.json`
4. Quick draft (720p):
   `python $env:USERPROFILE\.claude\skills\video-gen-by-muhsin\scripts\make.py gen_click_demo.py --work work --out out\v1 --name click_task_factory_demo_v1 --variants music --quick`
5. Final (1080p), after looking at the draft:
   `python $env:USERPROFILE\.claude\skills\video-gen-by-muhsin\scripts\make.py gen_click_demo.py --work work --out out\v2 --name click_task_factory_demo_v2 --variants music`

Output: `out\vN\click_task_factory_demo_vN.mp4` (+ editable .pptx and Script_and_Review_Notes.md).
Upload the MP4 (YouTube unlisted or Google Drive, link sharing on) and paste the link in the portal.

## Files
- `gen_click_demo.py`: the scenes and narration
- `video.config.json`: only the keys that differ from the skill defaults
- `stills/`: real screens from the factory run (filter log, a task package, clean-clone validate, report)
- `facts.md`: source of every number
- `make_stills.py`: how the stills were made from the repository files

Checked before packaging (on Linux, without PowerPoint): the generator runs, and every word cue resolves
with `assemble.py --strict` (nominal 2:48 with estimated voice timing). Not checked: the PowerPoint render.
