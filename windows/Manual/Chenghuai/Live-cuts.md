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
