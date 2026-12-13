# Recheck a single family without restarting

Use a private uncooked editor checkout. The shipping build and the visitor preview need no switches. Keep the AX log current and check VRAM before overlapping the editor commandlet with a game. Use a single game at a modest frame cap.

1. Save the current fitted stock, source PNGs and matching Unreal assets. Verify that the new `.chuv` digest matches the installed piece and corner order. For a geometry revision, rebuild the affected mesh and restart.
2. Open the development game with `-game -Live -LiveCut=RedPost`. The value is one family name from the fitted stock directory. The private test used `-ResX=1920 -ResY=1080 -windowed -ExecCmds="t.MaxFPS 48"` and hardware ray tracing. Let the map finish streaming.
3. Check the log for `live: releasing cut T_Ch_RedPost_` and each map to be overwritten. A fully loaded, edited texture package can now be written while the game runs. All other texture families retain their loaders.
4. Stage the new cut. Run the normal `chenghuai_round.py part=RedPost` import in that same checkout. Unchanged map digests skip reimport. Wait for a successful import and a **new** `live: hot assets:` line naming the changed packages. Check the lines that follow for errors. A changed timestamp alone is insufficient.
5. Request the same fixed cameras through `Saved/Live/shots.json` with a fresh ID. Check `done.json`, captures and frame times. For a candidate worth keeping, confirm with a fresh game. If the loader stays open, an import fails or a reload is incomplete, close only the test game and repeat the import before making a decision.

## Check on 12 December 2026

The original game retained the BaseColor package. A concurrent texture replacement failed with a Windows file lock. With the opt-in switch, the live process retained its PID through an oil → control → oil exchange. Both imports changed five 8192 px maps and their material instance. The coordinates were identical across cuts.

| Sequence | Commandlet | In-game reload | Four shots | Commandlet start to last shot | Rendered / presented FPS |
| --- | ---: | ---: | ---: | ---: | ---: |
| Control | 12.92 s | 2.32 s | 14.62 s | 33.35 s | 24 / 48 |
| Return to oil | 12.38 s | 2.26 s | 14.62 s | 32.40 s | 24 / 48 |

Totals include waiting for the asset writes to settle. Growth was timed separately. A full game load for the same oil took 25.71 s. For the rear shaft in `nanSouth`, the crop from (748,164) to (1220,927) differed from the initial oil render by 0.42 mean absolute RGB levels after restoring oil and by 4.10 levels with the other finish. Against independent cold launches, the two hot captures differed by 0.44 and 0.90 levels in this crop. The sky simulation, exposure and temporal accumulation introduce slight variation.

## Confirm that a live camera test applies

Use a private editor game with `-game -Live`. This is a control for a QA tool. It makes no permanent change to the visitor's camera.

Unreal 5.8 sorts the post-process stack on registration. A deferred native actor can register before FinishSpawning. With an incorrect sort order a camera adjustment appeared in the Reserve and inside the hall, while the outdoor courtyard still used its own values. The look and shot meter now receive their priorities before registration. The look has precedence over the rooms. Only the shot meter, which temporarily accelerates exposure adaptation, has precedence over the look. Requests report a failure if those priorities are out of order.

Start with an empty live look. From `windows`, after the game has loaded, run this in PowerShell. The two locations under the eaves and the two indoor locations must all go monochrome. Verify the same four views return to colour. Keep the same hour, field of view and fixed height in both captures.

```powershell
$views = @('meterEye=-10.15,-43.32,.75,-145,0', 'lightSide=-10.42,-45.01,.70,-158,6',
           'brickhall=-12.5,-46.75,.75,-11,-19', 'reserveArch=-28,0,-5.8,170,12')
try {
    python -B Scripts/live.py look 'post.ColorSaturation=[0,0,0,1]'
    python -B Scripts/live.py shots neutral @views --fixed-height --hour 15.75 --fov 70 --settle 1.6 --perf .67
} finally {
    python -B Scripts/live.py look --unset post.ColorSaturation
}
python -B Scripts/live.py shots colour @views --fixed-height --hour 15.75 --fov 70 --settle 1.6 --perf .67
```

Use the 99th percentile of max(R, G, B) minus min(R, G, B) in the 8-bit PNGs. In the failing case these were 175, 121, 0 and 0. All four should be within one code of zero for this test. Do not grade the wood from a diagnostic image.

Two fresh processes verified the four neutral views. In the 4K run all four percentiles were zero (11.3 s, median 34.25 FPS). The follow-up run used 1080p to keep load down. The four percentiles were zero again (9.9 s, 41.5 FPS). With the temporary setting removed they rose to 159, 121, 96 and 118 (10.3 s, 40.45 FPS). Compile time 10.68 s, no asset changes. No trial camera setting shipped.

### T7 camera checks

With the colour control in place the neutral gamma test scored 5.8/10 in 29.7 s at 24 rendered / 48 presented FPS. It lifted the red toward salmon under the roof. Cutting local highlight contrast to 0.18 helped the upper shaft, but a halo appeared in the sky above the entrance. Overall 6.2 in 29.5 s, then 25.8 s to check the wider views. A −0.48 EV exposure change protected detail at the top but made the gallery too dark, 6.1 in 38.5 s. These tests ran under the same 48 FPS cap with hardware ray tracing. The unchanged baseline scored 6.4. Exclude all earlier camera colour comparisons that lacked a working neutral control.

## Leave GPU room while waiting

For a private standalone `-game -Live` investigation, add `-LiveIdleFPS=3` next to the existing `-LiveCut=RedPost`. Keep the desired capture rate in `-ExecCmds="t.MaxFPS 30"`. After saving the last shot of a batch, the game reduces its frame limit until the next valid request. It restores the previous limit before posing or starting the timer. An intervening console change takes precedence. The guard also restores the limit when the subsystem shuts down. This only runs if explicitly requested in a game world. It leaves ordinary visits and PIE alone.

Keep watching the GPU. An idle editor still holds the assets in VRAM. Let a busy second process finish before a new import. For the T18 test the limiter went from 30 to 3, back to 30 and then to 3 FPS. The game took 20.3 s to save six RT views after waking, at a median 29.6 FPS, GPU 12.4 ms. In two quiet intervals in the AX log on 12 December, the previous standby at 19:57:52–59 measured 153–154 W and the slower standby at 20:02:45–56 measured 33–37 W. These are snapshots of the whole card. Another editor commandlet was periodically active.

## Windows visit after a material pass

For a kept material change, use the previous **tested, unpacked project snapshot** as a source of the matching code and compiler output. The reference directory must contain `Project/windows`, `Visit` and `manifest-Visit.csv` from the same Development build. Only use local snapshots that you trust. This path is for identical engine builds, C++, settings and plugins. Use a full build on any change to those inputs.

Run from the project checkout in PowerShell. Point the reference to an earlier verified build and the guide to the latest register. Use a fresh edition each time.

```powershell
$reference = 'D:\MuseeVision-Builds\20261213-0724-T48'
$edition = (Get-Date -Format yyyyMMdd-HHmm) + '-T56'
$preview = @{
    Reference = $reference
    Edition = $edition
    Guide = 'windows\Saved\Chenghuai-T56.html'
}
& .\windows\Scripts\preview_materials.ps1 @preview -CheckOnly
& .\windows\Scripts\preview_materials.ps1 @preview
```

The first command checks disk space, engine receipts, both file lists, SHA-256 fingerprints and the six runtime catalogues. Generated editor plugin binaries include build paths. The script takes all of those together from the original project snapshot. The second invocation repeats the checks and takes the new Content into an independent workspace on D. RunUAT cooks with no graphics device and stages and archives into that workspace. The program verifies that the game executable in the archive still has the original hash. The cooked assets include the normal hardware ray tracing settings.

The resulting archive is at `D:\MuseeVision-Builds\<edition>\Archive\Windows`. Keep the archive intact. Copy it to a new sibling `Visit`, compare hashes, and test the playable copy with its own user directory before publishing the dated entry in `windows\Builds`. The script stops at the archive so a failed test never changes a visitor's shortcuts.

The T56 check matched 496 source, configuration and plugin files plus the project descriptor. The new archive contained the same 33 checked map, mesh and material assets in its manifest. The cook processed 3,398 packages with no errors or warnings. The command took 158.29 s including 88.99 s for the cook, 64.42 s to stage and 3.91 s to archive. T48 took 272.24 s. Including the input checks and snapshot, the T56 script took 169.19 s. Copy and checksum verification took another 33.56 s for 80 files. These are local wall times with different background loads.
