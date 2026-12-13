# Stone and timber at Chenghuai

## What belongs where

The formal house and its garden have different construction traditions. A [Beijing courtyard](https://news.pku.edu.cn/info/7921/2758261.htm) orders its halls by axis, approach and status. The garden sits to one side, as at [Keyuan](https://xinwen.bjd.com.cn/content/s5e018696e4b078ea6922f05a.html). Its [framed views](https://ylj.suzhou.gov.cn/szsylj/ylys/201903/484421d38f504f5787a8f307925e3ad7.shtml) should change with the visitor's position. At the entrance the stair joints lead to the principal hall. At the pond the stone decks turn to change the view.

* The house retains grey fired brick floors. [Beijing practice](https://zjw.beijing.gov.cn/bjjs/xxgk/zcwj2024/gfxwj40/xxyx/436464671/2024060611455397127.pdf#page=15) distinguishes paved courts from architectural stonework. The hall uses the project's selected Qingbaishi from Fangshan. [Historic Beijing also used local sandstone](https://peking.bjd.com.cn/content/s62282db8e4b054a95575263d.html). The choice is particular to this house.
* [Qingbaishi sampled in Dashiwo](https://www.sciencedirect.com/science/article/abs/pii/S0950061819317684) is overwhelmingly dolomitic. Cross-check the grain and surface against [Zhang et al.](https://pmc.ncbi.nlm.nih.gov/articles/PMC6227961/). The exterior finish keeps the dressing marks, with selective wear on treads.
* For exposed stair joints use separate flush grey lime pointing following the nose. The [Beijing repair guide](https://www.beijing.gov.cn/zhengce/gfxwj/202405/W020240510514910875219.pdf#page=18) describes the colour and flush finish. Three millimetres is the trial width. The [conservation manual](https://icomoschina.org.cn/Upload/File/202307/20230726173326_3069.pdf#page=167) describes overlapping risers and the seated foot of the sloping side. Treat the dimensions as reconstruction choices, not construction specifications.
* At the garden bridge the granite is [Jinshan stone](https://szfy.wglj.suzhou.com.cn/fy-project/267), with quartz, feldspars and scattered dark grains. See the [local account of stonework and bridges](https://wwh.library.suda.edu.cn/Filedispp.aspx?ID=18400). The survey covers the supports as well as the path. The exposed seams between the paired decks remain open. The stone optics approximate partial pore filling near water. That is separate from the pond shader.

## Reproducing the cut

Use the UE 5.8 editor binaries built for this checkout, the local Content tree and the [Aevum quarry code](https://github.com/SherimaX/Aevum/tree/755eb3f/stone-fast/quarry). The geometry and the material script are versioned here. SourceArt, the PNGs and baked packages stay local. The following PowerShell example starts in the windows directory with a compiled editor. Set `$ue` to UnrealEditor-Cmd.exe and `$quarry` to the Aevum stone-fast/quarry directory. Use Aevum's CUDA Python environment.

```powershell
$project = "$PWD\MuseeVision.uproject"
& $ue $project -run=pythonscript "-script=$PWD\Scripts\chenghuai_stock.py" -unattended -nop4
if ($LASTEXITCODE) { throw 'Survey failed' }
python "$quarry\stock.py" Saved/Chenghuai.stock StepStone --orders Manual/Chenghuai/step-use.json --out Saved/Cuts --pixels 4096 --fast-png
if ($LASTEXITCODE) { throw 'Cut failed' }
python "$quarry\stock.py" Saved/Chenghuai.stock StoneKerb --out Saved/Cuts --pixels 8192
if ($LASTEXITCODE) { throw 'Coping failed' }
python "$quarry\stock.py" Saved/Chenghuai.stock Granite --orders Manual/Chenghuai/pond.json --out Saved/Cuts --pixels 8192 --fast-png
if ($LASTEXITCODE) { throw 'Granite failed' }
```

1. Compare the new bill of materials and hashes in Saved/Cuts with the retained family. Preserve earlier stock and baked assets on a separate drive first. Place just the revised family directory in SourceArt/Aevum.
2. For a new structural stone layout, pass `part=StepStone part=StoneKerb part=Granite structure meshes only=Structure only=GardenStone only=Frame` to Scripts/chenghuai_round.py using the same commandlet. A change in dressing or optical parameters that keeps identical .chuv bytes needs only the affected `part=` argument. Import skips identical maps. All five texture inputs and both displacement terms are read back in the instance.
3. Start the real museum with -Live. Use the same fixed pose, time and field of view on each pass. Verify hardware ray tracing in the log. Check both passes after the textures have streamed. A fast editor screenshot cadence does not predict 4K game FPS.

Each atlas texel is sampled at the corresponding 3D point in the measured solid. A four-byte CH01 header precedes one little-endian float32 XYZ in millimetres and UV per mesh corner. The SHA-256 in the stock list covers the body. The geometry bake compares every surveyed position with the compiled design at 0.025 mm tolerance. A stale layout stops the bake. Surface relief is converted from millimetres to centimetres for Nanite displacement. The Substrate material takes phase coverage, roughness, normal, reflectance and scattering distance. These are optical approximations to the grown constituents, not a chemical solver inside Unreal.

## Fitted sets

| Family | Aevum revision | Solids | Face mm per texel | UV body SHA-256 |
| --- | --- | ---: | ---: | --- |
| StepStone | 755eb3f | 190 | 2.452 | ed1b5598a0ff01ece21e07bd5871462afa31250300440e22e44fa0181ec851e9 |
| StoneKerb | dd15a76 | 1205 | 2.654 | 80b65d119e75543b59e90d593602b1544bd7b8c841e5767dd7ace81381353e89 |
| Granite | 4eaf867 | 91 | 0.923 | 1f80a1dddba8f9d3f114f2f84924a08d45cdfb4237fc71df6cbf1c5d7b334cfb |
| BankStone | 4eaf867 | 91 | 1.426 | aab39bf067ed0dd892262d8513e23fa05d96b08d0f4448560f8439ababe2b4a7 |

Round scores and timings are in [the Aevum experiment log](https://github.com/SherimaX/Aevum/blob/codex/aevum-grown-20261212/UnrealTest/results/GROWN.md). The initial independent survey took 11.37 s and produced a byte-identical 17,288,818 byte survey to the in-bake version without loading the museum map or replacing a mesh.

## Stair profile

The [component drawings](https://www.sohu.com/a/473039110_121124384) help distinguish the sloping curb, the supporting cheek and the apron stone. Each sloping stone seats in a rebate cut to 14 mm below the building datum. The 20 mm tread lap sets the projecting margin. The apron elevation now follows the paving, 6 mm proud of the reference approach. Raised paths need their own reference. At the main hall that means 32 mm relative to the building origin. A 10 mm first attempt was hidden by the 26 mm central path.

The 190 pieces include 42 treads, 20 aprons, 20 seats, 20 sloping curbs, 20 cheeks, 16 screen stones and 52 separate pointing and bedding pieces. The trial scored 6.8/10 against [the Beijing staircase](https://www.thepaper.cn/newsDetail_forward_24167257). The revised assembly reached 7.2. The 1920×1080 capped run produced 24 rendered and 48 displayed FPS. Compilation took 7.91 s, survey 11.34 s, cutting and export 1.49 s, baking 36.86 s and the game session 54.91 s including 28 s of capture. The bed of each step still showed a dark line.

Leaving the bottom of each riser square and pointing the bed flush removed the line. Only the walking edge wears round. This raised the joint score to 7.5/10. Stages took 4.44 s to compile, 11.36 s to survey, 1.50 s to cut and export, 36.38 s to bake and 48.62 s in game including 20.7 s capture. GPU time was 10.11 ms at the same 24/48 FPS test cap. Weathering is still overly uniform.

### T29 · Wear on the walking edges

Read the [flight schedule](Manual/Chenghuai/step-use.json) against the survey. The first apron number locates each route. The two halves of a tread share one set of footfalls. On the four-step approach to the main hall, the highest predicted loss is 0.416 mm. At the short going on the entrance flight it reaches 0.826 mm. The stair geometry, 9 mm rounded edge, level bedding and the 52 lime fills are unchanged. The pressure and slip assumptions describe a design scenario. See the [cutting record](https://github.com/SherimaX/Aevum/blob/cb7bf05/UnrealTest/results/GROWN.md) for the control and the two solver checks.

Judge the narrow return of light along the nose against [Prince Gong Mansion](https://www.thepaper.cn/newsDetail_forward_24167257). From a low angle, it now narrows and fades towards the curb. The larger surfaces still look too evenly mottled. **6.2/10** for the dressed surface, up from **6.0**. The joint and assembly scores above measure different features.

A warm cut took 0.95 s and transfer took 0.54 s. Reimporting only the material took 11.54 s. The nine-camera RT session took 67.53 s, giving 80.56 s in all. A ten-camera comparison with repeated views and fixed exposure took 62.97 s before and 63.31 s after. Median GPU time was 9.64 and 9.87 ms at 30 rendered FPS, 1920 × 1080, hardware Lumen, RT shadows and frame generation off. Only the review cameras used the fixed meter.

### T30 · How rain leaves a trace down the riser

Runoff follows the measured treads from the highest walking edge to the lowest. It enters each depression in the dressed stone, collects dust and leaves grains in the pore mouths as it drains. The [quarry model](https://github.com/SherimaX/Aevum/blob/755eb3f/stone-fast/quarry/runoff.py) checks water and sediment at each transfer. Use [step-use.json](Manual/Chenghuai/step-use.json) with the same survey. The exposure is a design assumption for a dry surface after a light shower. The upper platform and side slabs keep their earlier finish.

Compare the pale lines and the deposits below the lip in [the Beijing photograph](https://www.thepaper.cn/newsDetail_forward_24167257). A high dust load made the outer treads look rusty, **6.0/10** in 82.16 s warm at 30 FPS. Reducing that load to 0.39 g/m² raised the stair surface from **6.2 to 6.6**. The front faces have directional traces, with cleaner tops where people walk. The scale of the dressing marks remains hard to read at close range. Three-dimensional growth and export took 1.63 s, 3.05 s including startup. Transfer took 0.49 s, import 10.43 s and nine fixed camera shots 59.26 s. Total 73.23 s at 30 FPS, median GPU 9.41 ms with hardware ray tracing, the same exposure and no frame generation. No map or mesh bake was required.

## Platform

The lower course follows the perimeter, with the backing in the middle. The upper blocks have a separate set-out with joints clear of the column centres. The longest surveyed front block is 2.236 m. There are 418 lime joints in this batch. The K1 trial left a groove at the last riser, dropping the joint score to 7.1. Its separate pedestal close-ups showed an overly angular drum. K2 uses the same section rule on the coping and the treads. Only the exposed walking edge rolls over. The joint score rose to 7.7/10 at 24 rendered / 48 presented FPS with a median GPU time of 10.27 ms. The editor build, survey, two cuts, bake and game session took 123.38 s combined. The drum profile still needs a separate check.

## Column seats

The [Palace Museum's comparison of raised stone seats](https://www.dpm.org.cn/Uploads/File/2023/02/15/u63ec3cb1a5b6d.pdf#page=8) gives a Qing reference height of 15 percent of the square side. The actual examples vary. We adopted that proportion with a plain shoulder, using [a Beijing courtyard](https://www.sohu.com/picture/316132185) and [a palace colonnade](https://www.beijing.gov.cn/tsbj/sys/wx/202604/t20260402_4573590.html) as visual checks. The main hall seat is 91.2 mm high over a 608 mm square. The timber retains its old head elevation. The square and the round are separate mesh groups sharing one continuous mineral volume. The 63 bosses have 72 sides each.

The seat comparison rose from 5.4 to 7.1/10. The test took 146.77 s including a two-component bake and nine views. Median GPU time 10.46 ms at the same 24/48 FPS cap. A heavy bevel still casts a dark band at the bottom of the timber.

Taking the lower arris of the posts down to a 1.5 mm break removes most of that artificial band. Contact now scores 7.5/10 against the same courtyard example. The compile and patch took 4.46 s, the commandlet 32.22 s and the seven-view game session 56.12 s including startup (29.60 s for the cameras). Median 10.21 ms at 24 rendered / 48 presented FPS. The striping above the foot is a separate timber problem.

## A post comes from a single tree

Each of the 70 red uprights, including two short hanging posts, now has its own standing pine. The same three-dimensional stem is cut through both end faces and around the circumference. A position-stable log id, crown, annual increments and film load go in the manifest. Increasing the number of sides alone did not change the score. The old mesh already imposed a 64-side minimum. The 96-sided fitted cut stays within 0.094 mm of the nominal circle instead of 0.211 mm at the maximum radius.

References for the first finish were [a domestic courtyard](https://www.sohu.com/picture/316132185) and [a palace passage](https://www.beijing.gov.cn/tsbj/sys/wx/202604/t20260402_4573590.html). T1 moved the red post from the client's 3/10 to a provisional 5.6. The colour is too hot and the highlight too clean. The sheer number of brush-like stripes is resolved. 5.22 s stock and export, 41.92 s frame bake and 70.56 s game. Ten views, 24 rendered / 48 presented FPS, median GPU 11.35 ms.

At two new indoor camera positions the original bottom diffusion pass produced rectangular specular defects. Fixed roughness and fixed anisotropy controls did not resolve them. The retained graph uses an opaque pigmented backing and the transmitting upper layer. The bottom already includes volumetric pigment return. Verification cost 9.33 s graph bake and 45.81 s game, median GPU 12.72 ms at 24.2 / 48 FPS. A separate 17-shot traversal verified 14/14 walking waypoints at 47.4 FPS without generated frames. This checkpoint is a provisional cutting baseline, not a biological stand-growth simulation or a completed paint system.

## Screen openings in the main hall

A sweep of 95 vertical members and the doors found two rear nanmu posts almost completely buried in the middle pair of pine columns (165 mm plan overlap at the closest point). The front ends reached into the columns by 15 mm. The moving path between the open leaves was clear. The [Beijing record of interior woodcarving](https://wwj.beijing.gov.cn/bjww/resource/cms/article/bjww_362762/10861809/2020090816561436486.pdf#page=91) and [Prince Gong's Mansion](https://www.pgm.org.cn/pgm/xsyjou/201507/c4cd52e8cacf4c8ea9fdeb65e1a42d42.shtml) show the relationship between decorated frames and columns.

The two screens now share the structural grid and follow all four column profiles. Their ends are hollowed across their thickness, follow the belly of the stone at the base and fit the shoulder below the timber. A 0.4 mm fitting clearance is a modelling choice. The top rail ends between these jambs. The camera score for this intersection rose from 3.5 to 7.2/10. The ornament and lighting are still well short of the real room. All 14 visitor targets passed both before and after, including a return through both screens and the entrance. The opening between the innermost stiles is 1539 mm. Seated reference images at both ends of the screen remain essential for later changes to the post taper.

0.05 s edit, 15.79 s compile, 11.87 s survey, 41.38 s bake, 98.99 s game with 13 views and the walking route. Total 168.08 s. Median 45.3 rendered/presented FPS, GPU 11.39 ms.

## J2 · Fitting the outer frames to the timber and stone

The survey found that the lower jambs were intersecting the carved plinths by up to about 40 mm. Recut the back and lower return of each affected jamb to follow both profiles, including the chamfered foot of the timber. The room register is available in a survey with `CH_BUILD_GUIDE=1`. Run `python -B windows/Manual/Chenghuai/inspect_joints.py` after this survey. All figures are sampled radial clearances in mm, using the full enclosing turned profile. This does not test every possible door swing.

| Joint | Pairs | Smallest gap |
| --- | ---: | ---: |
| Exterior frame and carved base | 41 | 0.281 |
| Exterior frame and shaft | 41 | 0.273 |
| Interior screen and carved base | 4 | 0.343 |
| Interior screen and shaft | 4 | 0.340 |

J1 left a 0.051 mm interference at the lower break. J2 measures the actual radius at the offset. The assembled joint improves modestly from 6.4 to 7.1/10 against the Beijing and Prince Gong references above. A hard highlight at the shoulder disappeared and the jamb sits consistently behind the timber. The remaining contrast, overly bright post finish and coarse door grain still need work. The 13 locked views include a walk-up to the foot, a look along the opening and a comparison of the upper shoulders.

J2 took 0.05 s to edit, 4.50 s to compile, 12.99 s to survey, 43.38 s for the frame mesh only and 66.49 s to launch, warm up and capture. Total 127.41 s plus the independent fit check. Median 47.5 rendered and presented FPS at the 48 FPS review cap. Median GPU time was 10.11 ms with ray tracing on at 1920 x 1080. This is not the 4K performance test.

## T2 · The whole tree

[Aevum a15ff86](https://github.com/SherimaX/Aevum/commit/a15ff86) integrates daily weather, carbon and water supply, growth, branch mortality and year-by-year cambial deposition. Every round post comes from a different tree. The programme checks the enclosing rough octagon after seasoning before it cuts the finished timber. Regenerate [the column schedule](Manual/Chenghuai/timber.tsv) with `python -B windows/Manual/Chenghuai/timber.py` against the matching SourceArt package. The schedule records the surveyed position, finished length, bounding stock, species, growth and digest of the complete tree record. Tree records and maps stay out of Git. 70 were independently read back and verified. The range is 51–115 years, the smallest rough margin 2.32 mm.

Same shaft geometry, shader, sun and oil comparison as T1. The [Dacheng Hutong reference](https://www.xkb.com.cn/articleDetail/441604) and [Beijing colonnade](https://www.tripadvisor.com/Hotel_Review-g294212-d1846201-Reviews-Beijing_Summer_Palace_Hotel-Beijing.html) show why the new stock is still provisional. The implausible repeated knots on selected poles are gone. The red finish is still too uniform and too saturated. 5.9/10, up from 5.6. Measured repeat 6.93 s for 70 posts and six 8K maps including archive, 13.87 s UE import, no mesh build, 77.41 s game including launch and 14 views. Total 98.21 s before human inspection, median 47.5 FPS and 10.67 ms GPU at 1080p with ray tracing enabled.

### Craft standard for the next comparisons

Use the Palace Museum's smaller residences and gardens as the quality reference within the siheyuan footprint. The [palace wood survey](https://img.dpm.org.cn/Uploads/File/2024/09/09/u66de666dd845a.pdf#page=13) documents extensive conifer use in the Qianlong Garden. This does not identify every individual post as Korean pine. For painted poles compare the [official oil-work sequence](https://www.dpm.org.cn/auditions/masterpieces/detail/253769.html). For fine joinery use the [Juanqinzhai material investigation](https://www.dpm.org.cn/Uploads/pdf/5060/T00144_00.pdf#page=1), especially zitan over nanmu cores, and the [Shoukang Palace survey](https://img.dpm.org.cn/Uploads/File/2020/04/15/u5e96b7b0ea9fe.pdf#page=3) for the difference between principal and subsidiary floors. Finish, material and room function are separate choices. These are reference precedents, not a claim to reconstruct one particular historical building.

## T3 · Exposed heartwood in Chenghuai Hall

Use the [current timber schedule](Manual/Chenghuai/timber.tsv) for each measured post. The [order](Manual/Chenghuai/post-stock.json) identifies the six principal pieces by centre and diameter. The two 320 mm eave posts take a red finish. The four 350 mm columns at the facade and rear have a wiped oil finish. All six are single stems of *Phoebe zhennan*. The other 64 are single stems of Korean pine. This is a local design choice informed by the [Changchun Palace survey](https://img.dpm.org.cn/Uploads/File/2020/02/20/u5e4df79ac4361.pdf#page=10).

The installed shafts match all original corner positions and junction profiles. The tree histories and cut envelopes are in [Aevum 7dcbfec](https://github.com/SherimaX/Aevum/tree/7dcbfec/stone-fast/quarry/plants). Weather history, regenerated logs, source maps and imported assets are held locally. The ledger stores digests so a regenerated piece can be checked. The smallest predicted heartwood allowance for the six is 10.148 mm. The grade remains a visual target.

From `windows`, after creating the survey, set `AEVUM_WEATHER`, `AEVUM_YIBIN` and `AEVUM_FOREST` as described in Aevum. Use a fresh destination for each trial. Supply the same order when cutting just one family.

```powershell
python "$quarry\stock.py" Saved/Chenghuai.stock RedPost NanmuPost --orders Manual/Chenghuai/post-stock.json --out $trial --pixels 8192
if ($LASTEXITCODE) { throw 'Post milling failed' }
```

Archive the previous matching assets and stage the two output directories under `SourceArt/Aevum`. Use `part=RedPost part=NanmuPost structure` on the first bake after the new frame slot. Thereafter, for unchanged UVs and a change to the oil finish, use only `part=NanmuPost`. The [live comparison method](Manual/Chenghuai/Live-cuts.md) works on one family at a time. The painted and exposed sides sample 1.57 mm and 0.57 mm respectively. The second atlas improves close grain definition without moving, reusing or recolouring a second stem.

T3e scored 6.4/10 against 5.9 on T2. Compare the [old surfaces at Ling’en Hall](https://www.sohu.com/a/524480039_121119014) for relief and broad reflections. Atmospheric exposure, age and cut differ. The new clear timber is still too evenly striped and the red coating lacks depth. 11.78 s of cutting, 116.52 s for the first bake and map save, 95.32 s for a fresh game with 14 walking checks and 10 fixed views. 1080p ray tracing, median 24 rendered / 48 presented FPS at the test cap. Median GPU time 11.53 ms. Earlier one-time compile and resurvey took 23.70 s together.

## T4 | Turning and oil colour

Rebuild using [Aevum 842a776](https://github.com/SherimaX/Aevum/tree/842a776/stone-fast/quarry). The colour response grid travels with the source. For a new profile see [the layer study and data provenance](https://github.com/SherimaX/Aevum/blob/842a776/stone-fast/quarry/PAINT.md). The upper oil reflection is shaded in Substrate. No view or illumination is encoded in the maps.

Two principal red posts use a model of 朱红油. Sixty-four secondary posts use 二朱油. The relative red earth content of 28% is an artistic specification. [The conservation standard](https://wwj.beijing.gov.cn/bjww/resource/cms/article/363732/552304/2018011517372538586.pdf#page=40) identifies the type of pigments. The fields in `timber.tsv` record which surface, relative load and colour formulation each tree received. The transparent oil on four principal posts remains unchanged.

The [Qianlong Garden comparison](https://xinwen.bjd.com.cn/content/s68db5115e4b02424b0c0f1b4.html) is strongest at the doorway, where silhouettes in the sheen now move across an opaque ground. The long highlights still look too regular. Surface score 6.4/10 at 1080p against 5.9 for the previous finish. 10.11 s cut, 9.46 s import, 20.61 s for six fixed cameras and 45.75 s including reload, 24/48 FPS at the test cap. All 66 painted tree hashes and the layout digest matched. [All trials](https://github.com/SherimaX/Aevum/blob/842a776/UnrealTest/results/GROWN.md).

A fresh 4K game used 67.94 s for nine shots including startup, 24/48 FPS, median GPU 27.33 ms. It revealed a separate close-range defect in both the old and new versions. At 30–60 cm, the full-height triangles on the shafts could exhaust the Nanite candidate queue, breaking both post and wall. Doubling that queue fixed two views but failed head-on. No global settings were changed. This material checkpoint alone is unsuitable for a visitor release.

### T4.1 | Continuous shafts in the 4K game

At the default Nanite settings, seven of eight close views lost parts of a post. The worst kept just 9.319% red inside the test strip. The second queue increase hid most of the losses but would charge every room for the extra allocation. The retained frame splits only the turned wooden posts at intervals of at most 140 mm along each generator. It preserves the profile, the position and the film. Static geometry, lighting, live displacement and hardware ray tracing remain enabled. Each member still has one angular seam and one continuous cut.

Resurvey, recut both post families and use `part=RedPost part=NanmuPost structure meshes only=Frame`. The 70 stem fingerprints and all cutting axes matched. A few rounded survey radii changed reported stock allowance by at most 0.000027 mm. Of 90 closely fitting jamb and screen pairs, none failed `inspect_joints.py`. At 3840 × 2160 the eight red strips now all pass with 100% red coverage and no green through the wall. For a repeat use `python -B windows/Manual/Chenghuai/inspect_posts.py --capture` against a running 4K `-Live` game, or `--from <shots folder>`. Inspect the oblique edge and clear oil by eye too. The test checks the current views and exposure only.

Close-up score 1 → 6.4/10. No gain in paint realism beyond T4. 11.41 s build, 13.38 s survey, 12.47 s recut, 57.47 s frame and imports, 91.30 s game including 14 captures, 186.03 s total of timed stages. Median 24 rendered / 48 presented FPS at the test limit, 26.65 ms GPU. An additional six-check return walk in the west passage and seven shots took 69.13 s at 24/48, 24.98 ms GPU. A fixed probe at (−15.29, −31.19) was inside the jamb. The walk line at x = −15.75 m is clear.

### T5 | 收分 and the ends of the brackets

The house uses the Qing small-building rule. Following the [Shenyang Palace Museum explanation](https://www.sypm.org.cn/xinwen_2/1.html), a 3 m shaft starting at 270 mm ends at 240 mm. Use the actual length of the timber over the supporting stone. The 3,808.8 mm main eave shafts turn from 320 to 281.912 mm. The two short hanging stubs have no foot on the ground and keep their original profile. This round leaves the centre lines vertical and does not model 侧脚.

The heads of 68 uprights were cut again from the same source trees. The mill can reselect the start of the cut within the trunk. All 70 stem identities, feet and outside diameters at the foot survived. Minimum spare stock 21.253 mm. Each bracket or hanging rail sits on the chord across its actual thickness just below the lintel. The root is let into the receiving piece. There is no model of the invisible internal mortise. In the new survey the upper corners of 67 aligned bracket ends enter the receiving posts by 2.000–7.008 mm and 36 rail ends by 1.730–4.142 mm. The old corners missed by 5.528–10.024 mm and 13.440–16.969 mm respectively. The test excludes wall ends. Ninety sampled clearances around frame posts and screens pass with a minimum of 0.114 mm. Use `inspect_joints.py` against the schedule, joints and stock from the same survey.

Visual joinery 6.3 → 6.8/10 against the [Qianlong Garden eaves](https://xinwen.bjd.com.cn/content/s68db5115e4b02424b0c0f1b4.html). Compare the western gable and the top of the eave post. The sunglint is too wide and the exposed colour too hot. Wall, post and laid-in joints still need individual surface work. Baseline walk and 14 fixed views, 102.73 s at 1080p, 24/48 FPS. New timed stages in seconds, 11.00 compile, 12.85 survey, 12.48 cut, 58.92 selective bake, 154.61 for a fresh 4K game with 14/14 walk checks and 21 views. Total 249.86 s, median GPU 24.40 ms, 24 rendered / 48 presented FPS under the test cap. The eight 4K dropout probes all pass with no missing red coverage.

### T8d | Exterior oil colour

Use [Aevum 9ab4040](https://github.com/SherimaX/Aevum/tree/9ab4040/stone-fast/quarry) with the T5 post ledger. The [Forbidden City colour survey](https://www.tandfonline.com/doi/full/10.1080/13467581.2026.2725984) suggests 7.5R 3/8 as a representative exterior column. The colour of a card is a calibration target for diffuse reflection, separate from a photograph of a column under the eaves. The two simulated colour mixtures share the same new scattering law. Their CIE76 fit residuals for a 120 μm film are 2.52 and 2.85. Actual proportions are design choices.

Only the colour map of the red family changed. The two principal posts still take 朱红油 and the 64 secondary ones 二朱油. Keep the previous ground, surface relief, upper oil reflection and coordinates. See [colour trials](https://github.com/SherimaX/Aevum/blob/9ab4040/UnrealTest/results/GROWN.md) for rejected options. The sky and courtyard exposure settings also stayed as they were.

Against [the photographs](https://xinwen.bjd.com.cn/content/s68db5115e4b02424b0c0f1b4.html), 6.4 → 6.7/10. The bright end of the shaft retains more detail, although reflections are wider and the red hotter under the brackets. In the upward sample the fraction of red values above 250 fell from 27.5% to 4.1%. The 1080p repeat took 43.45 s at 47.4 FPS, including 2.18 s for the cut, 7.85 s for the partial import and 27.60 s for eight views. Plan preparation shared with C took 3.4 s. The 4K game repeated the measurement at 4.0%, with eight of eight continuous shafts in the coverage check. That independent run took 104.12 s including launch, 18 fixed shots in 75.8 s, GPU median 26.10 ms, 35.35 rendered and presented FPS with hardware RT and DLSS Quality under a 48 FPS test cap. It is not a 120 FPS performance result.

## T9 · Fine-laid Suzhou brick in the central hall and two ear rooms

The [Shoukang Palace survey](https://img.dpm.org.cn/Uploads/File/2020/04/15/u5e96b7b0ea9fe.pdf#page=5) records several module sizes. The design uses 565 mm here on the central axis and 500 mm in the two smaller rooms. The smaller building retains its own plan. The heading of each course follows the room. Border cuts share the remainder. Actual supports cut into each course. Six column feet, three back wall bases and two sections of low wall interrupt this pavement.

* Main floor, 19 × 14 blanks. Both ears, 5 × 10 each. The 366 individual fired pieces account for 97.94 m² after cutting. Thirty-two have inside returns.
* The installed thickness of 80 mm is a design dimension. Fourteen pitches share 10 mm of allowance. Half joints close the perimeter. Pressed lime, flour, grey fines and tung oil fill the 408 joint runs. The 0.22 mm strike is a trial. See [traditional putty](https://wwj.beijing.gov.cn/bjww/resource/cms/article/bjww_366081/510683/1443072079750.pdf#page=43) and [drying, rubbing and oiling](https://zjw.beijing.gov.cn/bjjs/resource/cms/article/300695/53604260/2019110416163591590.pdf#page=118).
* The eight bedding pieces and the 366 separate charges are in the [material register](Manual/Chenghuai/Materials.md). The field guide can look up individual charges by seed. `paving.py` verifies closed solids, position, layout hash, minimum cut, joint width, recess, complete support and coverage at every actual wall and post. The measured partition contains 10,168 cells.
* [Aevum 7a7f5bd](https://github.com/SherimaX/Aevum/tree/7a7f5bd/stone-fast/quarry) solves a through-depth effective kiln history, folded local clay structure and oxygen-limited iron chemistry. Its [four comparisons and limits](https://github.com/SherimaX/Aevum/blob/7a7f5bd/UnrealTest/results/GROWN.md) explain the choices. Oil uptake changes the body return. The clear upper layer has its own roughness and normal. The 2D inputs are sections through the fired material with unique coordinates. The fitted floor supersedes the old repeating fallback for this family alone.

Reproduce the geometry with the existing `CH_BUILD_GUIDE=1` survey. Run `stock.py $survey FloorLarge --pixels 8192 --out $fresh`. Preserve the previous source directory on D before copying just the resulting FloorLarge directory to `windows/SourceArt/Aevum`. Use `chenghuai_round.py part=FloorLarge structure meshes only=Paving` after the T12 migration described below. Omit `structure meshes only=Paving` for material changes with identical coordinates. Run the [register checks](Manual/Chenghuai/README.md) afterwards.

Fixed views with hardware RT against the [Qing paving photographs](https://xinwen.bjd.com.cn/content/s64d9a2c3e4b04df03a11dd25.html), 4.8 to **6.2/10**. The visible paste now follows only real joint contacts and no longer breaks into dashes. The texture is cloudy and the edges still too uniform. The kept variant took 75.54 s at 41.3 FPS with a 42 FPS test limit. Cached recut time was 6.08 s. One new 4K run started on coarse mips and failed inspection. The hall now requests this material on approach for ten seconds. An optional live-shot setting waits on material readiness without forcing any texture resident. Rerun at 3840 × 2160, hardware RT and DLSS Quality, 13 shots, first material ready at 2.55 s, all views in 60.4 s, 88.52 s including launch. Median 26.5 FPS rendered and presented under a 30 FPS cap, GPU 35.53 ms. This is a diagnostic sample.

## T10 · Polished surfaces and the reflection check

Use [Aevum e4da9c4](https://github.com/SherimaX/Aevum/tree/e4da9c4/stone-fast/quarry) with the same geometry survey. The installed finish is in the independent [paving schedule](Manual/Chenghuai/paving.py). Polishing at 1.72 and oil ageing at 0.81 are relative simulation inputs. The morning and afternoon appearance still depends on the light, angle and exposure. At 4K the warmer treatment and reflected post are closer to the [Taihe Hall photograph](https://m.bjnews.com.cn/detail/161758840715546.html). I rate the floor **6.9/10**. Fine breaks along the distant putty line and too much evenly distributed colour variation are still visible.

A fresh cut with `stock.py $survey FloorLarge --pixels 8192 --fast-png --out $fresh` matched all nine source files. Reusing the cut took 2.20 s, the new import 18.47 s and the initial eight-view visit 63.93 s including load. The UE import uses the packed roughness inside Optics. All five maps were resident for these shots.

### Fixed camera check

The dark moving squares on reflections persisted when the relief was disabled, and after replacing two optical interfaces with a single slab. Blending all the optical parameters lost the red reflection. Keep the material intact. In a standalone game with the bundled plugin, an unassigned DLSS RR preset now uses D only on the approach to the hall. This changes neither the screen scale nor the player's choice to use RR. The tagged setting is withdrawn on leaving and on EndPlay. The default model in this test was F. Setting the preset explicitly takes precedence. These are observations on the local 4090 and driver.

Run the private game with `-Live`. Redirect the [floor request](Scripts/chenghuai_floor_check.py) to its `Saved/Live/shots.json` in UTF-8, using a new `--id` on each visit. Pass the completed shots folder to the same script. The three low camera poses are identical. The detector counts clusters darker than their surroundings in one clear patch. A fixed line can also trigger it. Compare the pixel locations and inspect the images.

| Pass | Mark counts in three views | Flagged pixels per view | Median FPS | Machine time |
| --- | --- | --- | ---: | ---: |
| 4K F | 69, 73, 68 | 332, 316, 318 | 24.0 | 63.93 s initial |
| 4K D | 27, 31, 25 | 31, 33, 28 | 24.0 | 36.22 s warm |
| 4K native denoising | 35, 32, 34 | 40, 36, 36 | 24.0 | 20.88 s warm |
| 4K E | 120, 106, 78 | 627, 606, 397 | 24.0 | 20.94 s warm |
| 1080p hall switch | 0, 0, 0 | 0, 0, 0 | 29.9 | 85.98 s initial |
| 1080p explicit F | 33, 31, 30 | 171, 170, 161 | 29.9 | 88.29 s initial |

RT on throughout, with 24 and 30 FPS test limits. D had 22 common dark pixels across the three 4K samples, concentrated along a joint. F had one common pixel. Full 4K D median GPU time was 32.70 ms. The 1080p route went through the Salon twice. The engine reported F, D, F, D as the visitor entered, left and returned to Chenghuai. With F specified explicitly the result stayed F. Across the two runs, matched Salon and west doorway shots differed by 0.66 to 0.82 intensity levels on average on a scale of 255. The lighting varied between visits even in the control run. The museum test suite passed 15 checks, the three fitted fields passed the 10,168-cell volume check, and the 70-stem schedule is unchanged.

## T11 · Strike and wet-grind

The [Beijing masonry procedure, §8.4.2](https://wwj.beijing.gov.cn/bjww/resource/cms/article/363732/552295/2018011517345443015.pdf#page=72) describes packing against the string line, scraping the squeezed paste, rubbing down high edges, repairing small flaws and wet-grinding the paving. The [heritage courtyard guide](https://www.beijing.gov.cn/zhengce/gfxwj/202405/W020240510514910875219.pdf#page=31) gives the sequence for a Beijing house. At Chenghuai all 408 runs now end flush. Before this change a uniform 0.22 mm recess left a dark trench between pale borders. Only the filled shape changed. All 366 blanks, their firing and finish records, and the beds match T10. Regenerate with Aevum e4da9c4.

The three field fits total 7,626 tested cells after removal of the artificial air layer. There were zero isolated dark marks in the three repeated 3840 × 2160 checks, down from 27, 31 and 25. The junction still looks more uniform than the [Qing photograph](https://xinwen.bjd.com.cn/content/s64d9a2c3e4b04df03a11dd25.html). Floor quality **7.2/10** by eye. The local change took 0.02 s to apply, 13.35 s to compile, 15.01 s to survey, 4.95 s to recut and 52.46 s to bake. Launch and seven 4K shots took 62.50 s, including 33 s of capture. Total 148.29 s of machine work excluding waits. Median 24 FPS under the 24 FPS diagnostic cap, 30.57 ms GPU with RT and DLSS Quality. The full structure rebake dominated the cost of this one height change.

## T12 · Independent paving bake

The first use on a map that still has a four-part structure requires one `chenghuai_round.py structure` pass. It saves the level with the fifth component. The walls retain their original Structure component, collision and material order within that group. Both paving grades move together to Paving and retain blocking collision. Any change to the number of mesh bindings still requires a full pass. Subsequent geometry rounds use `part=FloorLarge structure meshes only=Paving` or the corresponding small floor family. When a wall, plinth or threshold changes the seat of a brick, resurvey all affected families and pass the relevant `only=` selections together.

On an explicit mesh selection the commandlet calculates the full building layout for consistent joint geometry. It omits UV transfer, procedural sections and collision cooking for other rendered groups. The normal editor, game, procedural water and visitor guards retain their complete build path.

On the same T11 source the one-time five-part bake took 114.66 s, including 38.72 s to save the level. The previous Structure round took 52.46 s. Paving alone took 36.93 s, then 20.42 s with unused mesh work omitted. For both selective runs SHA-256 matched before and after on the level, timber, structure, roof and glass packages. The actor audit matched all 433 entries by label, position and visible material inventory. The final five-camera RT control held the same **7.2/10** main floor at 30 FPS capped, 12.15 ms median GPU. Edit 0.01 s, compile 5.00 s, bake 20.42 s, launch plus capture 54.41 s, 79.84 s active. No kiln changes in this round.

## T13 · The side rooms, two gates, galleries and outer rows

[Shoukang Palace, pp. 5–6](https://img.dpm.org.cn/Uploads/File/2020/04/15/u5e96b7b0ea9fe.pdf#page=5) identifies fine-laid 410 mm square grey brick in the northern rooms and parts of the eastern range. It also records a variety of sizes and grades around the same palace. The secondary paving uses that face with a design depth of 60 mm, informed by the [400 mm traditional stock size](https://wwj.beijing.gov.cn/bjww/resource/cms/article/363732/655814/2018081316261092764.pdf#page=39). The coarser fabric and less polished surface are interpretive. The [gallery at Leshou Hall](https://www.dpm.org.cn/explore/building/236470.html) has much darker joints, while the [Imperial Ancestral Temple walk](https://www.beijing.gov.cn/tsbj/sys/wx/202604/t20260402_4573590.html) has broad worn edges and conspicuous repairs.

Paving waits until every gate drum, stone seat and supporting wall has been set out. The measurement includes the 40 mm collar below the gallery seats, removes the 50 mm intrusion into each wing kerb and closes a 10 mm gap above the festooned gate platform. All 16 envelopes passed 43,664 volume checks to the common precision of the schedule and the cutting survey. Total exposed clay area about 328.65 m². 2,253 units including 129 notched returns, 2,570 flush oil-paste runs, 54 bed solids and 59 contact footprints. The red sill, wall joints and other architectural parts are outside this grade.

Use Aevum 25436e4, `stock.py $survey FloorSmall --fast-png --pixels 8192 --out $fresh`, then `part=FloorSmall structure meshes only=Paving` after transferring the FloorSmall directory. All nine FloorLarge files matched T11. The level, masonry, timber, glass and roof package hashes matched before and after this selective bake.

Score by eye **4.6 → 5.7/10** for the secondary paving. Form and reflection improved. The grid is too bright and regular. Camera set sq1 covered 17 views with RT and DLSS Quality at 1920 × 1080. Median 28.8 FPS with 30 FPS cap and 11.06 ms GPU. Edit 0.03 s, compile 8.96 s, survey 13.91 s, cut 12.97 s, bake 34.02 s, launch and render 102.87 s. Total 172.76 s of active work. First import and texture residency are included.

## T14 · Oil putty at the secondary floor joints

[Beijing DB11/T 1350 table D.1, note 2](https://wwj.beijing.gov.cn/bjww/resource/cms/article/363732/655814/2018081316261092764.pdf#page=43) gives a weight ratio of 1 lime, 2 flour, 0.7 lampblack, 2.5 tung oil and allows grey fines instead. Lampblack is the secondary grade, while the larger hall bricks keep the lighter paste. The spectral fit uses lampblack and chalk pigment cards. Dispersion and the pale matrix remain approximations. The same absorption model applies to a true pressed joint and its feathered edge. The register checks the recipe and dry coefficients against the export.

Comparison with [Leshou Hall](https://www.dpm.org.cn/explore/building/236470.html) shows a quieter edge than T13. In diffuse light some joints now almost disappear. The field still needs more variation between units. Secondary floor **6.3/10** by eye. Only the diffuse texture and mixture record changed in the 8K set. No geometry bake. Export 8.58 s, Unreal import 10.36 s, launch plus 8 fixed RT views 57.42 s, total 76.36 s of machine work. Median 29.85 FPS under the 30 FPS cap, 10.55 ms GPU.

### T14b · Joint contrast at grazing angles

The retained dispersion estimate in Aevum ae62fdc gives a small dark line in shade, closer to the Leshou Hall photograph. The recipe by weight stays fixed. Across 589 perpendicular profiles on the gallery, centred on the projected physical joints, the median luminance difference against shoulders 18–24 mm away moved from +51 in T13 to +2.2 in T14 and −2.1 here, on an 8-bit scale. The comparison controls are the previous T14 shots. **6.4/10** at 30 capped FPS. Cut 7.48 s plus 42.15 s for import, hot reload and eight views, total 49.63 s. GPU 10.50 ms.

Three earlier finish trials were rejected, each compared with T14 in four views. Strong grit looked speckled (5.6/10, 30 FPS, 30.19 s for import, reload and render), general foot wear softened the whole field (6.1, 29.75 FPS, 33.02 s) and less oil made the reflected light too broad (6.1, 30 FPS, 31.11 s). These shared 4.30 s of layout and about 2–3 s each to recut. The GPU check stopped a fourth cut as another Unreal session started. None of the rejected finishes were retained.

### T14c · The exposed arris

The joint stays 0.714 mm. More putty is caught where a grain has broken from the dressed edge. Compare the [worn arrises at the Imperial Ancestral Temple](https://www.beijing.gov.cn/tsbj/sys/wx/202604/t20260402_4573590.html). At the entrance the line is clearer in reflection. In the rear room some straight runs still look mechanical. **6.5/10** for the secondary floors. Cut 6.53 s, import and 4 RT views 32.93 s, total 39.46 s. Median 30 FPS capped, GPU 10.39 ms.

### T15 · The covered walks

[The covered walk at Leshou Hall](https://www.dpm.org.cn/explore/building/236470.html) has staggered paving. On the long walks and the deeper turns leave the cross joint continuous and shift the short joints half a pitch every other course. Both end pieces share the cut evenly. One-piece returns at the steps are intact. This is a reading of the photograph, not a measured reproduction of that building.

The secondary schedule now has 2,273 fired bricks, 2,598 putty groups and 54 bed groups. All 2,121 bricks outside the ten walks and returns match the previous cut by location and complete firing record. All nine main-hall exports match T11 byte for byte. Check transverse cuts through every course, excluding the seats that interrupt the putty. The full 19-field volume audit passed, as did 18 guide tests and 43 grower tests. Paving was the only mesh rebaked. The level, frame, structure, roof and glass hashes were unchanged.

**6.6/10** for the secondary floors, up from 6.5. The stagger reads in the reflected light along the walk. The lines are still too even and hard to see on the turns. Edit 0.04 s, compile 8.42 s, survey 13.46 s, cut 7.20 s, import and paving bake 34.36 s, cold RT run 76.13 s including seven diagnostic views of the window corners. Total 139.61 s for 13 views. Median 29.9 FPS at a 30 FPS cap, GPU 10.39 ms, 1920 × 1080.

## T16 · The window plinth and the splayed return

The [Beijing Old City repair guide](https://zjw.beijing.gov.cn/bjjs/xxgk/zcwj2024/gfxwj40/xxyx/436464671/2024060611455397127.pdf#page=48) specifies an 八字柱门 on each face of a 槛墙. Each of the fourteen bays now has one square seat under the paving and a splayed brick body up to the underside of the sill board. The 110 mm return, 120 mm flat and 340 mm wall thickness are design dimensions. All fourteen bases meet their boards and the entire 3D stock export matches T15 byte for byte.

Preset D left the white slits visible. Reject that change, **4.5/10**, 28.6 FPS and 61.65 s. The splay alone created two visible discontinuities under the same lighting, **4.1/10** at 30 FPS. Compile 5.40 s, survey 14.72 s, bake 36.02 s, render 64.08 s, total 120.22 s. With the height input at zero in memory, the light vanished in all four checked internal views. That diagnostic took 65.01 s at 30 FPS. See [Epic's discussion of Nanite displacement at hard normals](https://dev.epicgames.com/documentation/unreal-engine/working-with-naniteenabled-content#nanitetessellation).

Keep the splay together with a dressed edge on the masonry. The brick master receives four physical distances in vertex colours, each zero on one side of a quadrilateral. The height returns to the cut within 8 mm of the edge, at approximate scale for very large faces. The photograph, normal and roughness still cover the face. 4,465 quadrilaterals covering 1,850.52 of 2,021.56 square metres of total surface including hidden faces can displace. The remaining caps and shared profiles retain their cut geometry. Rebuild the shader with `chenghuai_round.py masters part=BrickFine structure meshes only=Structure`. No shared room materials changed.

**6.4/10** for this assembly against a previous 4.5. The intrusive white lines are gone. The brick is a scanned placeholder and the hard transition to the wood still looks new. The bright pixel count fell from 5,582 to zero in five fixed 1080p views, with zero also in those five 4K views. Check the comparison with `Manual/Chenghuai/sills.py --shots Saved/Live/shots/edgeProof_rt`. Edit 0.01 s, compile 8.00 s, material and bake about 31 s, eight 1080p RT views 67.59 s. About 107 s of completed stages at 30 FPS, 10.54 ms GPU. Desktop update interrupted an additional 32 s of startup. Separate seven-view 4K check 77.03 s at 24 FPS capped, GPU 28.70 ms. The earliest 4K control frame predates full brick mip residency. Use that one only to compare the gap.

### T17 · Arriving in a side room

The [Leshou Hall gallery](https://www.dpm.org.cn/explore/building/236470.html) makes the stagger and separate units legible. In the museum the same cuts that looked quite clear in a settled test shot blurred into one surface on first arrival. Request the fine brick, secondary floor and red post textures once for twelve seconds as the viewer enters a side room. The hall retains its existing request. Nothing changes the texture pool or the visitor frame limit.

**6.4/10** for the eight-second arrival, up from 4.2. The score applies to this opening view alone. Three fresh RT processes started at the same window pose at 3840 × 2160 with a 30 FPS test cap. In the brick crop (1910,607) to (2867,1012) the 95th percentile of the absolute two-pixel diagonal luma difference rose from 1 to 7 in both retries. On the floor (2550,1771) to (3020,2019) it rose from 3 to 9. The control took 42.59 s. Edit 0.02 s, build 16.36 s, no bake, run 45.27 s, total 61.65 s. The repeat took 40.81 s. All three samples measured 33.3 ms per frame, GPU 26.0, 26.5 and 25.8 ms respectively.

### T18 · Three surface trials, all rejected

The [Beijing guide, table B.0.7](https://zjw.beijing.gov.cn/bjjs/xxgk/zcwj2024/gfxwj40/xxyx/436464671/2024060611455397127.pdf#page=146) gives separate thickness ranges for the hemp and grades of filler. [Korean pine tests](https://www.woodj.org/archive/view_article_pubreader?pid=wood-53-3-301) report 2.24% total radial shrinkage. The [Palace Museum](https://www.dpm.org.cn/light/378652.html) and a [covered walk](https://wanderingasia488898786.wordpress.com/2018/12/29/forbidden-city/) were the visual references.

The control reproduced all six maps exactly after PNG decoding. The 66 shafts, colours, film, tree history and layouts stayed fixed throughout these tests. Only the surface profile and its normal changed, one effect per trial. The angular reflection of the screens remained conspicuous. The red between highlights still looks too even.

| Surface | /10 | CUDA compile s | Cut s | UE import s | RT views s | Active total s | FPS | GPU ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original | 6.7 | cached | 2.10 | cached | 23.2 | 55.0 | 29.8 | 10.88 |
| Seasonal radial recovery through the ground | 6.7 | 13.15 | 1.71 | 10.97 | 20.2 | 54.2 | 29.4 | 11.24 |
| Final filler drawn round the shaft | 6.5 | 12.70 | 1.49 | 9.92 | 20.8 | 52.8 | 29.3 | 11.46 |
| Levelling three colour passes and a clear finish | 6.7 | 14.11 | 1.57 | 10.53 | 20.9 | 54.7 | 29.5 | 12.85 |

Six views at 1920 × 1080, DLSS Quality with hardware RT, capped at 30. Totals include map staging and reload, with a cold game for the control. Shared trial setup took 2.90 s. The editor session stayed open for 318 s including GPU waits and review. The moisture and movement parameters are assumptions. Under that model the first change was only 0.68 micrometres RMS. The second cut flattened the surface too far. The third was indistinct. All 18 original inputs and Unreal files matched their backups on return. The only retained change concerns the [idle test session](Manual/Chenghuai/Live-cuts.md).

## T19 · How much pigment stays in the brush stroke

Both vermilion entrance columns and the other 64 painted posts keep their original trees, turning, ground and finish. The two colour coats over the pad exchange a local volume of pigment with the same volume of binder. The [three laboratory mixtures in Table 2](https://www.mdpi.com/2079-6412/14/12/1545) anchor the lightness response. Their effective pigment volume fractions are 13.1%, 18.5% and 25.3%. Particle packing and the amount transferred by the brush are estimates. The earth and vermilion mixture is a design choice.

The [Aevum cut at 969857d](https://github.com/SherimaX/Aevum/blob/969857d/stone-fast/quarry/PAINT.md) exports pigment fraction in the blue channel of RedPost Optics. Its scattering response is already in the diffuse integral at each point. The other materials retain their existing channels. Reflection, normal and film thickness remain independent of this change. All 60,689,242 occupied samples retain their original tissue and film values.

Of [nine trials](https://github.com/SherimaX/Aevum/blob/969857d/UnrealTest/results/GROWN.md), trial I lifted the pillars from 6.7 to **7.0/10**. The [corridor reference](https://k.sina.cn/article_5725496905_15544264900100hkok.html) has a little more change across the solid colour than the earlier cut. Matching all three laboratory colour coordinates caused pink spots. A lightness fit with smaller clusters left the reflections clear. The bright bands from the screen still look too broad in the shade. Looking up at the capital loses detail in direct sun.

| Check | Cut s | Import s | Capture s | Total s | FPS | GPU ms |
|---|---:|---:|---:|---:|---:|---:|
| Trial I, warm, 1080p | 1.41 | 9.36 | 25.3 | 45.74 | 29.8 | 18.86 |
| Existing map, cold 4K | cached | cached | 40.3 | 68.70 | 24 | 26.25 |
| Final export, cold 4K | 2.00 | 12.17 | 41.4 | 86.09 | 24 | 26.39 |

Seven fixed cameras each, hardware RT, DLSS Quality, 30 FPS at 1080p and 24 at 4K for diagnosis. The last total includes 0.66 s of staging. A fresh growth plan added 3.40 s and the first kernel compile added 14.67 s separately. The final colour map is byte identical to trial I. The adjacent stone, timber cores and other wings received no colour correction.

## T20a · Clear the water stair

Use [the garden bureau's discussion of banks and platforms](https://ylj.suzhou.gov.cn/szsylj/ylwh/201903/e4c58ee8bdc846df95bb493cf544727c.shtml) to read the contrast between naturally stacked banks and the dressed stone beneath a waterside building. The [three-step bridge at the Master of the Nets Garden](https://www.yzwb.net/news/yysp/202508/t20250809_247897.html) is a local example of cut Jinshan stone and steps meeting a small pond. The museum landing has a different plan and purpose.

Seven fixed views revealed the piled bank rising through the axial stair. Two stones in its opening came out. Flanking stones moved as whole objects, using their actual extrema with 12 mm left at the masonry. The cut lists for the building and the joinery are byte identical to the previous ones. The new [survey check](Manual/Chenghuai/water_stair.py) rejected the former arrangement and confirmed the clear width of 1,500 mm. At x = 10,650 mm the visitor stop moved off the stone. Its pond-side face is at y = −52,800 mm.

| Bank | Grade / 10 | Edit and compile s | Survey s | Mesh bake s | Capture s | Cold game s | FPS | GPU ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Previous | 2.5 | cached | cached | cached | 37.7 | 67.32 | 29.8 | 10.02 |
| Open stair | 4.0 | 15.41 | 13.42 | 64.68 | 37.2 | 65.95 | 29.7 | 10.46 |

The 159.46 s active round used 1080p, DLSS Quality and hardware ray tracing, limited to 30 FPS. The cold game time includes capture. The mesh-only bake left the original procedural stop in the saved map. The subsequent refresh of the Chenghuai actor and save took another 166.62 s and a separate reload took 17.40 s. The loaded guard coordinates match. The paths, labels, classes, transforms and static mesh bindings of 1,739 other actors agreed across the level save. The opening exposes an unsupported lower stone, an exaggerated sharp edge and a patch of earth that need further work.

## T20b · Dress and bed the water stair

The two stones still rise 100 mm at a time. Each stone spans 1,500 mm. Allow 297 mm of stone and a 3 mm joint per going. The arrises roll over 8 mm above and 11 mm below, with corners of 19 and 27 mm in plan. These dimensions are trial choices for the design. The principle of [setting individual tread stones on a built base](https://lhsr.sh.gov.cn/jnylwh/20211018/3a15c2977bdd4d1ab52f68770d381e94.html) also allows a narrow bed to be seen under the nose.

The upper and lower blocks have separate shoulders. They sit on a 5 mm bed above a 403 mm plinth. A 6 mm joint bears on the lower footing, whose bottom is 40 mm below the nominal deep pond bed. The eight solids all closed, with two triangles to each measured edge and no intersecting positive-volume bounding boxes. Nine surface traces and three capsule sweeps passed after reopening the bake.

Compared with the [Jinshan stone steps in Suzhou](https://www.yzwb.net/news/yysp/202508/t20250809_247897.html), the silhouettes and bearing improve from 4.0 to **5.2/10**. The generic surface still draws lines inside the single stones and a patch of earth shows beside the east end. Seven affected 1080p views at 29.9 FPS with DLSS Quality, hardware ray tracing and a 30 FPS cap took 38.0 s, median GPU 10.40 ms. The 128.96 s round included 10.21 s for edits and compilation, 10.41 s for measurement, 40.88 s to bake and 67.46 s for a cold game including capture. A separate collision check took 13.46 s.

## T20c · One block across each tread

Compare [the waterside stair at Pingjiang Road](https://k.sina.cn/article_6001412643_165b64a23001009rmx.html) with [the three-step bridge in the Master of the Nets Garden](https://dfzb.suzhou.gov.cn/dfzb/szdq/202112/4c93672a41b34ea29ae3bfe68a08ddb8.shtml). Use the first to read the contact between bank, stone and water. The second is a garden example of dressed Jinshan stone. We set out our own stair at the flower hall. The dry control removes the false divisions through the risers. Minerals continue across the returns. The edge treatment looks too regular and the tread is still speckled like new work. **5.9/10**, up from 5.2, for the stair only.

The fitted Granite group has 24 existing bridge members, a footing, a plinth, two treads and four placed fills. The cutting record of every bridge member matched the earlier export. Both treads came from Jinshan_Granite_6. Cut the upper 228 mm stone at 407.5 mm into the block. After 4.5 mm saw loss the lower cut starts at 640 mm. The effective mineral loads differ by depth. The walkable heights from three collision lanes read back at 300, 200 and 100 mm.

11 fixed views including four bridge checks at 1920 × 1080 with hardware RT, DLSS Quality and a 30 FPS cap. Median 15.0 rendered and 30.0 presented FPS, 10.53 ms GPU. The measured stages totalled 208.75 s including 13.77 s compilation, 18.06 s survey, 0.63 s setup, 1.24 s layout, 2.09 s cut and lossless export, 3.05 s verified copying, 85.71 s import and structure bake and 84.20 s in game. Capture time was 46.3 s. The independent reload and collision test took 24.76 s. Other jobs shared the CPU during this bake.

## T20d · Damp stone at the foot of the stair

Use the [site order](Manual/Chenghuai/pond.json) to apply the pond datum to only the footing and plinth. Capillary rise in the plinth is about 46 mm above the water at −280 mm. The [steady balance](https://doi.org/10.1098/rspa.2007.1855) is a first estimate. A [comparison granite](https://horizon.documentation.ird.fr/exl-doc/pleins_textes/pleins_textes_7/b_fdi_53-54/010016472.pdf#page=5) supplies the front coefficient. The chosen pore capacity and drying rate need a local check. Omit the order for the T20c dry stair.

The dry and damp exports have identical geometry bindings, height, normal and mineral images. The colour and optical changes were confined to the two exposed members. In the straight-on pond camera, median encoded luma over x = 641 to 1289 and y = 665 to 678 changed from 190.5 to 165.8. At y = 463 to 493 the change was +1.0. These are image values and can vary with exposure. The [Pingjiang steps](https://k.sina.cn/article_6001412643_165b64a23001009rmx.html) have a less even lower edge with much deeper alteration. **6.0/10** against 5.9. Keep the damp transition. The broad face above still looks newly cut.

5 views at 1920 × 1080, hardware RT and DLSS Quality. Median 16.7 rendered and 30 presented FPS with a 30 FPS cap, 11.54 ms GPU. The 107.45 s active time covers 2.75 s to cut the shared plan, 4.10 s to verify and stage the results, 20.68 s for Unreal (5.55 s importing) and 79.93 s in game including 33.5 s for capture. No new survey, mesh rebuild or level save.

## T20 · Bake the garden stone separately

A change to the terrace previously passed through the wall and rockery build. The garden stock now travels in the GardenStone mesh together with the blue stone, paths, earth and pond bed. Use `part=Granite structure meshes only=GardenStone` for a new cut layout. Include `only=Structure` if the bank rocks or house are also changed. For an optical change with identical corner data, use `part=Granite` alone.

A one-time complete architecture bake is needed when changing from five static components to six. A first verification attempt stopped after 130.74 s because the check expected Glass instead of Glass_Translucent. The previous packages were restored and verified. The final split compiled in 16.07 s. The complete bake and map save took 162.21 s. The scene inventory of 1,739 other actors with 1,466 meshes matched after reopening. The same holds for the visitor guard, nine floor measurements and three capsule stops. This reload took 28.49 s.

On repeat, the independent garden bake took **20.51 s** including 0.52 s to build the 15,386 triangle mesh. Compare 40.93 and 45.97 s for the geometry-only Structure passes. The level and other five packages had identical SHA-256 values before and after. Seven fixed views with hardware RT at 1920 × 1080, DLSS Quality and a 30 FPS cap took 87.78 s including cold launch and 42.0 s of capture. The median was 15 rendered and 30 displayed FPS with 13.93 ms GPU. Median absolute RGB differences in six comparison views were one or two 8-bit levels. Reflections change with the water. The stair remained **6.0/10** at the lower iteration cost.

## T20e · Flower hall terrace

[Platform sections](https://jjc.slxy.edu.cn/info/1992/2155.htm) distinguish the enclosed earth from the stone facing. The [Xiangshan builders](https://www.xiangshanbang.org.cn/news01/139.html) record the separate work of dressing the step edging and granite paving. See also [the terms for retaining stones and terrace paving, p. 118](https://zjt.hubei.gov.cn/zfxxgk/zc/qtzdgkwj/202212/P020221205728415227189.pdf#page=118). These precedents inform the construction. Chenghuai uses its own dimensions.

The 5,100 × 1,500 mm terrace finishes at +300 mm. The five footing pieces stop against the projecting base of the hall. Six front and side stones turn the corner above them. Two measured volumes describe the earth fill without simulating compaction. Allow 4 mm for the lower bed and 6 mm for the upper. Cut five border pieces and seven paving stones 130 mm thick. The middle cap covers the full stair. The heads on successive rows break joint. There are 27 separate lime runs including the beds. At the sides both the kerbs and the pebble fields terminate on the terrace faces. The old east kerb projected 204 mm beneath the terrace.

The installation retains all 32 cuts and fills of the bridge and stair. Each of 82 solids has measured corner bindings. The 8K sheet now has 492 projections. All three floor levels, all three visitor sweeps and the six untouched packages passed. Run `python -B Manual/Chenghuai/water_stair.py` from windows to check the courses and joints.

Compared with [the stone landing on Tiger Hill](https://www.klook.com/en-SG/activity/12527-tiger-hill-ticket-suzhou-hangzhou/) and [the edge at the Lingering Garden](https://en.wikipedia.org/wiki/Lingering_Garden), the terrace rose from **3.9 to 5.8/10**. The joints now follow the individual stones. The surface still looks too uniformly granular. Exposed ground shows east of the lower steps.

12 views with hardware RT at 1920 × 1080 and DLSS Quality, 30 FPS cap. 29.3 FPS rendered and displayed, median GPU 11.79 ms. Edit 0.02 s, compile 18.03 s, measure 20.28 s, grow and export 4.85 s, verified transfer 4.11 s, import and mesh 38.59 s, game 108.82 s with 48.2 s of capture. About 194.7 s total plus 24.57 s for a separate collision reload. Other Unreal work overlapped startup.

The first 1080p view from behind the doors lost much of the joint detail near the centre. A separate 3840 × 2160 check resolved the granite across the same area. The green gap beside the steps was still present, including from directly above. Six 4K views took 90.08 s including 46.5 s of capture, median 12 rendered and 24 presented FPS at a 24 FPS cap, GPU 21.52 ms. Neither cap is a gameplay benchmark.

## T20f · East return at the water stair

Take the shape of the adjoining rock before cutting the return. [Suzhou's garden bureau](https://ylj.suzhou.gov.cn/szsylj/ylwh/201903/e4c58ee8bdc846df95bb493cf544727c.shtml) describes meeting formal masonry with broken rock at waterside buildings. Here a small raking stone occupies the opening to the right as seen from the pond. Its surface falls to the pond, well below the upper tread. The 358 × 319 × 263.1 mm blank starts a tenth Jinshan block. Its nine-sided footprint measures 0.102 m². The largest plan envelope of the local bank triangles between −150 and 149 mm clears the return by 14.6 mm or more. Both open margins are 12 mm. All 129 mesh edges occur twice.

The east corner went from **3.5 to 4.4/10** against [the Pingjiang bank](https://k.sina.cn/article_6001412643_165b64a23001009rmx.html) and [the Tiger Hill stair](https://www.klook.com/en-SG/activity/12527-tiger-hill-ticket-suzhou-hangzhou/). Less flat ground is visible. Too much of the exposed edge still looks like a small extra tread. The first two views streamed some surrounding ground or rock late. The low and oblique views show the same problem with the bank fully resolved.

Seven fixed 4K hardware RT views at a 24 FPS cap and DLSS Quality. Median 13.4 FPS rendered, 24 presented, GPU 21.89 ms. Source transfer 0.01 s, compile 7.89 s, survey 16.21 s, grow and export 4.41 s including 0.473 s for growth and mapping, transfer 3.66 s, material and mesh 35.11 s, game 97.05 s with 42.5 s of shots. About 164.3 s of work plus a separate 19.01 s saved collision check and GPU queue time. The 82 existing quarry and joint records, three walking lanes and six other packages passed.

## T20h · Mineral balance in the pond masonry

The 83 existing bindings and their UVs are unchanged. Aevum revision e7e9863 reduces mica nucleation in Jinshan granite. The cut model contains about 3.6% dark flakes, an estimate across three simulated blocks. The [study of Suzhou quarry sources](https://www.asmosia14.si/files/2025/08/ASMOSIA-XIV-ABSTRACTS.pdf#page=42) informed the direction of the change.

The water stair rose from 6.0 to 6.1/10 and the terrace from 5.8 to 6.0/10. The exposed edges still look newly cut. The seven 4K ray-traced views took 38.9 s at a median 21.9 FPS under a 24 FPS test cap. Active time was 127.2 s including export, staging, import and a fresh game. See [the grower record](https://github.com/SherimaX/Aevum/commit/e7e9863) for the measurements and rejected tooling trial.

## T25 · 岸石 · Setting the pond edge

The axial water stair and the two ends of the bridge stay in dressed Jinshan granite. The adjoining shore uses [Taihu limestone](https://xiaobao.nju.edu.cn/d3/02/c18184a316162/page.htm). Follow [Suzhou's account of informal banks](https://ylj.suzhou.gov.cn/szsylj/ylwh/201903/e4c58ee8bdc846df95bb493cf544727c.shtml) for the changes in projection, height and the small recesses between stones. [Traditional setting methods](https://lhsr.sh.gov.cn/jnylwh/20210430/30fff9dfa77d4174a750e7e3214b0fc4.html) include spanning several lower stones with a single upper block.

### Where to look

At the stair, look along the low return on the right, then back at both sides from the bridge. Two stones just outside the stair reach down to the pond bed. The edge line bends under the water pavilion. The upright scholar stones and the taller mound are separate entries in the register. They still use substitute materials.

### Stone order

The [setting list](Manual/Chenghuai/bank.json) records 50 foot stones and 41 caps. Each station is a persistent ID taken from the first survey in tenths of a millimetre. Each radius sets the spacing of fractures in the parent rock. The order gives the geological origin and the rigid placement in the garden in millimetres. The axes rotate local rock into garden coordinates and default to the identity matrix. The orientation of a vein follows its block while the free water surface remains horizontal.

The two courses were laid out independently in plan. An upper stone can rest across more than one lower stone. The fit check uses the projected faces to find the closest vertical approach. For each overlap polygon the difference in heights is linear, so the extreme occurs at a vertex. Within 1 mm of first contact, the projected center of volume must fall inside the convex hull of the support points. The narrowest clearance between conservative plan outlines in one course is 7.80 mm. The vertical allowance between courses is about 0.21 mm. Checks apply to the full resolution geometry before shading and Nanite simplification. They omit friction, force transfer, fill, foundation piles and soil settlement.

### Reproducing the bank

From the same Windows project folder and Aevum environment as above, choose a fresh output folder on D. Preserve the last set before promoting a trial. Compile the optional CPU library in the [quarry guide](https://github.com/SherimaX/Aevum/blob/4eaf867/stone-fast/quarry/README.md#cpu-use-while-the-gpu-is-occupied) to reproduce these bytes. Omit `--cpu` from both steps for a CUDA build. Each stone keeps its natural surface without sawing or polishing. Five images feed the Substrate material. A sixth, the isolated roughness image, is useful for inspection.

```powershell
$batch = Join-Path 'D:\Aevum-Backup' ('bank-' + (Get-Date -Format yyyyMMdd-HHmmss))
if (Test-Path -LiteralPath $batch) { throw 'Choose a fresh output folder' }
$bank = Join-Path $batch 'BankStone'
New-Item -ItemType Directory -Path $bank | Out-Null
$surface = Join-Path $bank 'BankStone.chbk'
python -B "$quarry\bank.py" Manual/Chenghuai/bank.json $surface --cpu
if ($LASTEXITCODE) { throw 'Bank formation or fit failed' }
python -B "$quarry\stock.py" $surface BankStone --orders Manual/Chenghuai/pond.json --out $batch --pixels 8192 --fast-png --cpu
if ($LASTEXITCODE) { throw 'Bank material failed' }
```

Install the ten matching files from that BankStone folder in `SourceArt/Aevum/BankStone` in the isolated project. The import verifies both the BK02 geometry fingerprint and the CH01 UV body. The editor checks all 1,375,920 corners against the material registration. Generate the survey with `chenghuai_stock.py` after replacing the geometry. On the first installation with five existing GardenStone slots, use `part=BankStone structure` to save the sixth binding. From then on, `part=BankStone structure meshes only=GardenStone` updates one package. A material-only change with identical geometry and UVs uses `part=BankStone`. If the pavilion boundary has changed, run `Scripts/chenghuai_check_stair.py guards` in a separate editor commandlet. It checks the three lanes of both walks before saving the level. Run it again without `guards` in a fresh session, then run `Manual/Chenghuai/water_stair.py` against the matching schedule and stock survey. Regenerate the material register with the latest bindings.

The retained BK02 file has SHA-256 `7ca7359bfb12e28f09f9a56ded1fd243cb5f5caa4611c0fcaf21c1b750c78c43`. The 91 enclosed surfaces total 139.94 m². The 8K atlas uses 273 separate charts. The [pond order](Manual/Chenghuai/pond.json) supplies the water level at −280 mm. The 0.143 mm effective pore radius and 38° contact angle give an estimated capillary rise of 82 mm. These values are model assumptions. There is no applied moss tint. The formation model follows joint sets and dissolves carbonate preferentially along bedding. This version still has a continuous outer skin without through-holes.

The local ledger measures physical clearances from the installed triangle envelopes. The lower bound is 22.96 mm at the stair, 18.01 mm along the paths, 30.68 mm at the bridge and 19.5 mm below the pavilion. The contact calculation places 42 feet in open water. Eight remain inside the bank. Of the 91 stones, 41 sit in a second course. The 4,095 pairs passed the separation check. The smallest horizontal clearance of intersecting height ranges was 7.80 mm. The vertical clearance between courses is about 0.21 mm. None of these measurements is a structural rating.

At the pavilion, rock once rose 382 mm through the walking surface. The refit lets a visitor reach all three positions at the front, each with the centre of the capsule 50 mm behind the edge. A 300 mm radius and 900 mm half-height match the visitor. The three lines on the stair still reach 300, 200 and 100 mm in turn. The remaining 1,739 actors matched on transform, static mesh and material bindings.

Compare the stones and the space beneath the deck with [Furong Pavilion seen across the water](https://commons.wikimedia.org/wiki/File:Zhuozhengyuan_Furongxie_October_1984.jpg). **Pavilion edge 3 → 6/10.** The edge is clear and the diagonal view no longer shows a stone through the floor. Several stacks still look rounded and the building needs bearings over the water. The 15 fixed 1920 × 1080 views ran at a median 30 FPS with hardware ray tracing and a 30 FPS limit. GPU time was 11.27 ms. Active time was about 216 s for the trial, including a cold import, a 24 s collision check and an 87 s game run. A five-view control with the original moon visibility restored took 59.2 s at 30 FPS and 11.33 ms on the GPU. Saving the level when the moon was up changed the directional light used by the water at startup. No art or colour parameters were changed for this control.

## Pavilion footings

At startup the sky actor now registers the sun first. After registration the astronomical clock controls both lights as before. This keeps a level saved after moonrise from assigning the moon to the water shader's single directional light during the day. A nine-view test with the same map, clock and material settings took 73.5 s at 29.6 FPS and 11.91 ms GPU time. In an afternoon water sample the green channel returned from 14 to 38, close to the former 36. Two extra basement comparisons changed by about 2–3 display levels out of 255, in different directions.

[The Suzhou Gardens Bureau](https://ylj.suzhou.gov.cn/szsylj/ylwh/201903/e2e2a80479bf46b7977a8c6ece126555.shtml) describes the stone beams and supports of a waterside pavilion. In the [Furong Pavilion photograph](https://commons.wikimedia.org/wiki/File:Zhuozhengyuan_Furongxie_October_1984.jpg) the eye can follow the supports through the shade to the surface of the pond. Chenghuai uses its own dimensions. The four Jinshan granite piers line up with the two outer posts and the two joints between the three stone members. Each pier is 400 × 260 mm in plan, starts 910 mm below the project datum and ends at −106 mm. The 6 mm bed of grey lime reaches the beam at −100 mm. These are choices for the virtual assembly. No capacity or foundation design is inferred from the photograph.

The four piers came from separate blocks, numbered 9–12. In the saw file the Jinshan family now has 91 pieces. The survey recovered all 75,438 corners. The largest rounding distance was 0.002 mm. A visitor reached all three positions by the water and all three lines on the stairs on reload. The comparison outside the changed assembly found the same 1,739 actors and 1,466 meshes. The register lists 112 entries. All 46 automated checks passed.

**Pavilion edge 6.0 → 6.6/10.** The central bearing points and the open spans make the platform look better supported from the bridge. The granite still reads as new, particularly at the sharp band of light across the wet face. The standalone trial took about 378 s. The edit to the stone members required 13.5 s to compile. The survey took 20.1 s, the CPU cut 183.6 s, checks and copying 4 s, the bake 54.1 s and the reload 20.5 s. The first 12 views took 82.1 s at the 30 FPS test cap, with 10.89 ms median GPU time. A repeat after the limestone texture requests had settled took 70.3 s at 30 FPS and 11.67 ms. Both tests used 1920 × 1080 with hardware ray tracing. A superseded attempt timed out after about 216 s. These times omit the wait for other work on the graphics card.

## T31 · Making the four tables

| Room | Type | Length × width × top height in mm | Pieces |
| --- | --- | --- | ---: |
| Chenghuai | [翘头案 with pierced ends](https://www.dpm.org.cn/collection/gear/231887.html) | 2000 × 420 × 820 | 23 |
| Linchi | [Round-legged desk](https://www.dpm.org.cn/collection/gear/230618.html) | 1500 × 750 × 820 | 30 |
| Linquan | Painting desk | 1900 × 800 × 800 | 31 |
| Changnan | [Open tea table](https://www.dpm.org.cn/collection/gear/229543.html) | 1100 × 600 × 800 | 25 |

Each table occupies its former floor rectangle. The pieces adapt the silhouettes in the Palace Museum photographs to the room and the objects already on display. The [Nelson-Atkins side table](https://art.nelson-atkins.org/objects/2064/side-table) gives a second point of reference for the mitred frame and floating panel. Our moulding profiles, scrolls, internal joints, clearances and dimensions are design choices. The drawings do not document the interiors of the antiques.

The end rails meet the long rails at mitres with hidden tongues. Thirteen individual boards have grooved edges or tongues, an outer shoulder clearance of 0.65 mm and 0.15 mm between adjacent shoulders. The finished surface sits 0.15 mm below the rim. Ten tapered-section battens slide into housings cut across those boards. The long altar apron returns as a scroll at each leg and the two pierced end assemblies stand on shoes. On the other tables the round posts lean outwards. The high stretchers leave room for the sitter. The remaining purple finish in this round is a placeholder.

From the windows directory, use Python 3.13 with NumPy and manifold3d 4.0.0. Run `python -B Scripts/chenghuai_joinery.py Manual/Chenghuai/tables.json --out SourceArt/Chenghuai/Tables` on a fresh checkout. Choose a new output directory for a repeat. Inspect the resulting order, hashes and member bounds before replacing a previous set. The tests in `Manual/Chenghuai/test_tables.py` check solid intersections and float32 export topology. The native importer checks the room dimensions, reflects the winding at Changnan and keeps the simple fallback on source checkouts without the local files. The playable scene uses the baked Frame. A finish revision can reuse the same geometry.

The four assemblies passed 1,453 pair checks, 109 closed-surface checks and an independent repeat export. The new survey differs from the previous one by exactly 40 removed and 109 added members. The other 52,009 survey rows agree after omitting local group numbers. All ten views used the same cameras, daylight, display settings, 1920 × 1080 resolution, hardware Lumen, ray-traced shadows and 30 FPS cap.

**Tables 3.0 → 4.5/10.** The painting desks no longer have squared feet and the altar has a legible pierced silhouette. The dark purple surface still hides the construction. The previous footage averaged 29.95 FPS and 11.23 ms GPU time. The fitted round measured 29.85 FPS and 13.59 ms. Setting out, fitting and copying took 0.65 s, compilation 10.75 s, survey 19.06 s, the frame bake 68.14 s and the game session 71.62 s. The measured steps total 170.22 s excluding design and the separate 61.95 s control.

## T32 • Four trees for four tables

The Huali stock slot uses the Aevum saw from commit b8a577b. Generate the
four .chft files and their orders from the joinery plan first. Survey the
installed geometry, then cut the Huali family with those orders and the
corresponding Chenghuai.stock. Keep the Huali.chuv, Huali.stock.json and
all seven maps together. Bake the Frame section and save the Chenghuai
bindings on first installation. If only a finish changes and the layout hash
is identical, import only the Huali maps.

The commissioned layout contains 109 members across 3,186 charts. Rails,
legs, board faces and pierced ends all sample their real positions in one
trunk per room. The register checks piece counts, assignment, growth archive
digest and cut coordinates. The live binding check covers 52,118 groups.
The furniture change leaves the geometry and the earlier stock intact.

Reference views for the upturned altar are [the Palace Museum table](https://www.dpm.org.cn/collection/gear/231887.html)
and [the Met side table](https://www.metmuseum.org/art/collection/search/39613).
Compare the other frames against [the painting desk](https://www.metmuseum.org/art/collection/search/39614)
and [the open table](https://www.dpm.org.cn/collection/gear/229543.html).
The first sawn set moved from 4.5 to 5.6/10 by eye. The legs and aprons
remain too bright and the colour is too uniform across different trees.
The matched 1080p hardware RT pass held its 30 FPS cap with a median
11.50 ms GPU time. Integration and verification took 305.05 s of successful
steps plus 80.07 s of superseded work and a 96.86 s independent control.
This is an intermediate material trial. The walking build needs its own
4K check.

## T35 · Matching the painting desk legs

Use Aevum e2d7bbd for the Linchi and Linquan orders. All 109 parts use the existing face charts. Reimport only the Huali surfaces after validating the stock hash. The four legs of each desk come from a common stretch of stem, their pith directions turned towards the outside corners. Each end rail shows radial figure. The compiled material register lists corner error and stub clearance by member. The first four-way rip exposed a knot beneath a knee. Grade each blank against its actual parent log before accepting the cut.

Seven comparison views per side, t35clearBase and t35clearNew, plus the t35pairBase control. 6.1/10, up from 6.0. The grading is visible close to the legs and rim. Bright window light still washes out the wood. The 1080p hardware RT trial held the test cap of 30 FPS. GPU times were 11.93 and 10.31 ms in the paired run. Recut 3.704 s on first use or 0.332 s warm. Allow 0.38 s for transfer, 11.92 s for import and 90.25 s for both sets of views including startup and the live package reload. This is a workshop run. The T33 walk remains frozen.

## T36 · 朱红油 over dressed nanmu

Aevum b9a4ab3. Use the two NanmuVermilion orders in Manual/Chenghuai/post-stock.json for the principal 320 mm eave shafts. The direct finish follows a precedent for smooth single timber described in the [Beijing study of grounds](https://wwj.beijing.gov.cn/bjww/resource/cms/article/bjww_362762/10824555/2020070714172527053.pdf#page=87). The choice of a single coloured film is a design for this hall. The west and east shafts returned mean dry thicknesses of about 39 and 37 µm over sampled areas. The 64 red pine posts retain their three applications on a sealed ground. The four clear oil posts stay inside. Read timber.tsv for the tree and paint profile of each member.

Use the same survey and UVs. The RedPost command in these notes reimports the colour, optical properties, phases, normal and height from an 8192 cut. The active graph uses the coating roughness and index above a diffuse return computed in Aevum. The wavelength calculation happens on the cut. Unreal performs the view-dependent lighting in RGB.

Compare t36aBase, t36bBase and t36bSingle. Two direct passes smoothed the earlier mottling but scored the same 7.0/10. Kept one pass at 7.2. The visible timber direction is more continuous. Reflections still look broad compared with the glossiest [Qianlong Garden posts](https://xinwen.bjd.com.cn/content/s68db5115e4b02424b0c0f1b4.html). Under the 1080p 30 FPS test limit with hardware RT and DLSS Quality, the eight final views measured 29.1 FPS, 12.13 ms median GPU. Cold cut 14.82 s with recompilation, transfer 1.95 s, import 20.06 s and full successful capture 70.96 s. Total 107.79 s excluding edit, safety holds and interrupted renders.

### T38 · 13 December 2026 · Plane the two eave shafts

Aevum follows the same trunks and coating schedule as T36. Sixteen divisions guide successive tangent cuts. Cutting takes place before sampling wood and the vermilion layer. The nominal cylinder, sockets, UV layout, end seats and 64 controls stay in place. The displaced surface changes by up to 0.196 mm on the two sides. See the [timber preparation sequence](https://wwj.beijing.gov.cn/bjww/resource/cms/article/363732/552298/2018011517355194040.pdf#page=29) for the traditional starting geometry. The stroke schedule is a reconstruction.

Reject a regular succession of planes. Retain the softer, irregular highlight seen from the open court and pond side. T36 7.2 to T38B 7.3/10 by eye. The [reference](https://xinwen.bjd.com.cn/content/s68db5115e4b02424b0c0f1b4.html) shows a much sharper reflection than the present oil. Eleven 1080p views at 30 FPS capped, 11.77 ms median GPU, Lumen HW and RT shadows. Preparation and recut 5.17 s, transfer and native import 16.55 s, launch, render and exit 67.03 s. Total 88.75 s excluding contention, with 136.09 s in interrupted launches of the rejected version. No mesh rebake.

### T39 · 13 December 2026 · Clay beneath the garden roofs

The covered walk, flower hall and water pavilion now have 405 individually fired and ground square bricks, 462 pressed joints and three compacted beds. The original three continuous stone walking surfaces have gone. The stone kerbs, supports and adjacent rooms remain in place. The order covers 61.98 m². Eight returns fit around six column seats. The 8K cut uses 5,245 charts at about 1.09 mm per top sample.

The [Astor Court account](https://resources.metmuseum.org/resources/metpublications/pdf/A_Chinese_Garden_Court.pdf#page=64) guides the sand bed, setting, lime, bamboo fibre, tung oil and final grinding. The 410 × 410 × 60 mm stock, 66 mm bed and 0.714 mm joint are dimensions for this museum. Each bed contributes its own fired grinding dust to the visible joint face. This detail adapts [fine brick repair practice](https://wwj.beijing.gov.cn/bjww/resource/cms/article/363732/655814/2018081316261092764.pdf#page=43). Proportions, oil capacity and the depth of the rubbed layer are estimates.

Use Aevum `2c0f1e2` or later. Run the stock cut for `GardenTile`, then use the Chenghuai stock import with `part=GardenTile`. The first import also needs `structure` for the additional GardenStone material slot. Later changes to this surface can skip the map and mesh build. Run `python -B Manual/Chenghuai/paving.py --saved Saved --family GardenTile` in windows to audit the fitted volumes against the survey.

The first build took 8.98 s to compile, 18.43 s to survey, 50.13 s to cut, 1.72 s to transfer, 215.01 s to bake and 72.50 s to capture. White lime scored 5.3/10 at 29.7 FPS against 4.5 for the previous stone at 29.15 FPS in 80.15 s. An additional 77.91 s check ran at 29.35 FPS after warming the other materials. The rubbed face improved the match to [Ouyuan](https://4travel.jp/travelogue/10838641) and [the Astor Court](https://www.metmuseum.org/art/collection/search/78870) to 5.8. It took 224.6 active seconds with an interrupted capture and a five-camera completion at 28.9 FPS. The guard also stopped one launch after 5.23 s.

Correcting the vertical joint samples removed the isolated pale points in all three close crops. The retained floor scores 6.0/10, with weak variation between tiles at walking distance. The last pass took 0.51 s to compile, 60.62 s to cut on the CPU, 1.80 s to audit, 2.18 s to transfer, 12.25 s to bake and 79.20 s to capture. Ten views at 1080p with hardware Lumen and ray-traced shadows measured 29.8 FPS at the test cap of 30, with 11.49 ms median GPU time. These times omit the wait for other projects and separate tests.

### T41 · 13 December 2026 · Clear finish on the entrance posts

Aevum `b4a0f53` carries the same 20% clear layer in the saw cut and in the Unreal Substrate binder. The upper oil follows the longer plane marks while it levels over the short ridges. The [clear oil schedule](https://swj.beijing.gov.cn/zwgk/zfcg/zbcjgg/202408/P020240827603364564965.pdf#page=59) provides a precedent. Our single colour pass, 7.95 and 7.52 µm clear layers and residual roughness are model choices.

All six chart regions of stems 20 and 21 were checked. The colour and phase images stayed identical. Height, normal, optics and roughness changed only within those regions. The other 64 shafts were untouched. Use the RedPost import alone after this cut.

The reflected eave and lower stone are more distinct. The open sun remains pinker than the [palace photographs](https://xinwen.bjd.com.cn/content/s68db5115e4b02424b0c0f1b4.html). Score 7.3 to 7.4/10 over eleven hardware ray-traced views at 1080p, with a median of 29.8 FPS under a 30 FPS cap and 12.56 ms GPU. Setup 5.27 s, selection 2.57 s, cut and encoding 0.83 s, transfer 1.10 s, bake 13.49 s and capture 72.19 s. Total 95.46 active seconds.

### T42 · 13 December 2026 · Heat across the kiln

Aevum `0b93892` gives the garden order a nominal 980 °C peak, informed by [the Jiangsu account](https://news.jschina.com.cn/scroll/szyw/202303/t20230303_3173643.shtml). A range of ±50 °C for ordinary tiles is an assumption. The cooler and hotter settings of the same kiln change sintering, iron, carbon and remaining pore space. The indoor firings are unchanged. The 405 garden bricks keep their clay and their exact fit.

Differences between tiles are clearer under the painting desk. The remaining weakness is the loss of seam detail farther from the viewer. Rating 6.0 to 6.1/10 over ten hardware ray-traced 1080p views. At the 30 FPS cap, 30.0 FPS median and 13.46 ms GPU. Cut 4.224 s, audit 1.157 s, transfer 1.873 s, selective import 16.407 s, capture 79.163 s. Total 102.82 active seconds.

### T43 · 13 December 2026 · A fine visible joint

The garden order uses 0.8 volumes of brick powder per volume of lime in the exposed joint face. Aevum `325f9c4` preserves the deeper lime, bamboo and oil, and all 405 firing histories from T42. Only the compound and the bevels at its contact edges changed colour. The farthest changed sample on brickwork was 2.73 mm from the joint. The other five texture channels were identical. The [Suzhou example](https://4travel.jp/travelogue/10838641) shows legible courses with restrained joint contrast. The chosen proportion is a visual estimate.

Ten fixed hardware ray-traced views at 1080p, 30 FPS cap. Estimated 6.1 to 6.4/10. The courses remain almost perfectly straight and the hall takes a blue cast in shade. Median 29.65 FPS, 13.04 ms GPU. Cut 4.149 s, check 1.796 s, transfer 2.039 s, bake 15.060 s and capture 77.627 s. Total 100.67 s active time.

### T45 · 13 December 2026 · Daylight at the Linquan writing desk

The [Astor Court photographs](https://www.metmuseum.org/art/collection/search/78870) show the subdued grey of the court paving in shade. The north wall in our study and the fired tiles both went blue. The cut, thermal profile, oil, daylight and ray tracing remain unchanged. Camera white balance now approaches 6500 K inside the flower hall during daylight. The target follows the existing daylight curve and returns to 5300 K at night. The time interpolation also runs during the transition through the door.

The [X2D camera manual, page 39](https://cdn.hasselblad.com/manuals/X2D-100C-User-Manual/User_Manual/X2D_100C_User_Manual_v1_EN.pdf#page=39) suggested the two white balance test points. This is an Unreal white balance adjustment. It does not reproduce Hasselblad colour science. The temperature is a photographic choice. The reference lacks a grey card.

| Linquan daylight | By eye /10 | Build s | Capture s | Active s | Median FPS | GPU ms |
|---|---:|---:|---:|---:|---:|---:|
| 5300 K | 6.4 | cached | 111.66 | 111.66 | 30.0 | 13.64 |
| 7500 K | 6.4 | 8.53 | 104.30 | 112.83 | 29.95 | 11.75 |
| 6500 K | 6.7 | 6.80 | 108.65 | 115.45 | 30.0 | 11.10 |

The shade preset made paper and the view of water too yellow. The middle setting had less cast on the wall while retaining the distinction between the desk and the darker chairs. In an interior tile crop the average blue minus red fell from 70 to 34 display levels. The entrance still reads cool. Check t45base, t45shade and t45cloudB, each 16 fixed 1080p views, DLSS Quality and hardware ray tracing, 30 FPS test limit, including evening, night, main hall and salon basement. No texture bake. One interrupted launch and human review excluded. A separate 71.68 s walking run reached the desk at 30 FPS and 10.90 ms GPU once stationary. Eight of nine walk images were saved as two requests landed on one frame.

The earlier T43 standalone preview uses the previous camera. It packaged in 384.03 s. A capped 3840 × 2160 walk cleared both thresholds and verified hardware ray tracing. At a 24 FPS test limit, mean GPU times were 28.64 ms on the porch, 36.34 ms inside the main hall, 27.33 ms in Linquan and 28.93 ms at the pond. Those measurements do not establish 120 FPS.

### T46 · 13 December 2026 · Wet grinding in Linquan

A second wet grind on the flower hall’s clay tiles left the score at 6.7/10 against the [Astor Court](https://www.metmuseum.org/art/collection/search/78870). The change in sheen did too little to improve the regularity of the floor. Restored all 16 original files. Median 29.2 FPS at a 30 FPS cap with 11.38 ms GPU. Cut 13.59 s, validation 2.26 s, transfer 2.88 s, bake 21.65 s, capture 89.48 s. Total 129.85 s.

### T47 · 13 December 2026 · Red earth in the entrance colour

Aevum `46e0684` speeds up the survey reader. All 20,083,356 values matched the previous reader byte for byte. Aevum `c716a62` blends pigment absorption and scattering over the two previously grown nanmu shafts. The [historic account](https://www.visitbeijing.com.cn/article/4J79jfD8Q3r) gives proportions for two prepared paints. An equal-solids interpretation with our modern ochre reproduced too little red in the shade. Rejected at 7.0/10 with 29.2 FPS and 11.82 ms GPU. Cut 16.57 s, transfer 1.45 s, bake 15.92 s, capture 67.57 s. Total 101.51 s.

Red earth at 16% of dry pigment volume brought the mean unlit lateral charts closer to the selected [7.5R 3/8 survey reference](https://www.tandfonline.com/doi/full/10.1080/13467581.2026.2725984). West 2.73 to 1.27 ΔE76, east 2.52 to 1.21. The fraction is an estimate for this particular simulation. Compare the daylight on the upper shaft to [Qianlong Garden](https://xinwen.bjd.com.cn/content/s68db5115e4b02424b0c0f1b4.html) and the [sheltered eaves](https://www.metalocus.es/en/news/selldorf-architects-interpretation-center-will-open-public-first-time-a-palace-forbidden-city). The shadow retains its red while the open face is less saturated. The sky reflection still looks too pink.

Score 7.4 to 7.5/10. Eleven fixed hardware ray-traced 1920 × 1080 views, 30 FPS median at a 30 FPS cap, 11.74 ms GPU. The comparison pass used 25.79 s for the CPU trial, 1.27 s to transfer, 12.47 s to bake and 77.04 s to capture. Total 116.56 s active. Timings exclude unrelated GPU queue time and aborted launches. The final CPU order reproduced all six rendered maps, the layout and the texture metadata byte for byte in 17.56 s. Only the optical profiles in the provenance record needed replacing after validation. The surface beneath the paint is unchanged. All 68 other posts kept their existing records.

For further pigment comparisons, use the T41 or T47 fast PNG master and supply `--pigment-only` to the Aevum recoat command. When the film or geometry changes use the corresponding full coating or cut path. Refresh the register and timber schedule after each accepted order.

## T48 · Rubbed upper edges below the posts

The 63 raised drums now bear on seats with a 1.8 mm radius along the exposed top perimeter. Four divisions trace the quarter circle on each side. The bottom and the height of the bearing surface stay fixed. The [Fengxian Hall photographs](https://www.dpm.org.cn/Uploads/File/2023/02/15/u63ec3cb1a5b6d.pdf#page=8) and [Qianlong Garden](https://www.metalocus.es/en/news/selldorf-architects-interpretation-center-will-open-public-first-time-a-palace-forbidden-city) provide context for the stone-to-paving junction. The dimension is our choice for a seat standing 2 mm above the floor.

Use [Aevum e1002b1](https://github.com/SherimaX/Aevum/tree/e1002b1/stone-fast/quarry) and the previous installation. Run `seat_edges.py --source $installed --before $originalSurvey --after $newSurvey --out $fresh --cpu` then `chenghuai_round.py part=StoneKerb structure meshes only=Structure`. Only 63 of the 52,985 surveyed solids changed. The fitted sampler retained 7,041 chart positions, the other 1,142 StoneKerb pieces and the mortar. The 90 sampled joinery pairs still clear one another, with a minimum gap of 0.114 mm. The map and every baked asset outside Structure kept the previous checksums.

I rate the seat junction 5.9 to **6.1/10**. The broken black line at the west corner gives way to a slim return of light. The pale square still needs better contact with the darker bricks. Ten fixed views for each treatment, UE 5.8 hardware RT, DLSS Quality at 1920 × 1080, frame generation off. Both sets held the 30 FPS test cap at the median. GPU time was 10.38 ms before and 10.29 ms after.

The active trial took 189.57 s. The build took 15.48 s, survey 20.04 s, cut 8.66 s, transfer 2.69 s, Structure import and bake 68.61 s, switching back to the saved trial 3.42 s, and capture including launch 70.67 s. The independent control ran for another 69.73 s. Timings exclude the graphics queue, backups and review.

## T53 · The stone below the main hall posts

The six pairs of square seats and round drums share quarry blocks 32, 33 and 34 with three corner stones and two platform footings. [The order](Manual/Chenghuai/stone-bed.json) identifies all 17 cuts. The grower keeps the site coordinates, 4.5 mm saw kerf, wear, bedding and seed. It changes the minerals growing in the same folded bed and their optical response.

[The Dashiwo study, table 2](https://pmc.ncbi.nlm.nih.gov/articles/PMC6227961/) reports QM-2 as 99.1% dolomite, 0.5% quartz and 0.4% mica by mass. The 67.4 µm section size describes the group. The palette uses measured powder spectra and an estimated compact-stone response. The [Forbidden City survey](https://www.tandfonline.com/doi/full/10.1080/13467581.2026.2725984) gives 10YR 6/1 as a field reference. Spectral scattering, light path and the mica analogue are approximations.

Use [Aevum 4599f9f](https://github.com/SherimaX/Aevum/tree/4599f9f/stone-fast/quarry) on the T48 survey and source. Run `assay.py --source $installed --survey $survey --out $fresh --blocks Qingbai_StoneKerb_32 Qingbai_StoneKerb_33 Qingbai_StoneKerb_34 --cpu` and reimport with `chenghuai_round.py part=StoneKerb`. For a fresh order pass `--orders windows/Manual/Chenghuai/stone-bed.json` to `stock.py`. Use the fitted pass to preserve any earlier local changes to the mortar.

By eye the bases improve from 6.1 to 6.3/10. The shaded drum has a quieter blue cast. In direct sun the square seat and the side of the drum now read as the same warm carbonate. The block still appears thin where it meets the paving. References include [Fengxian Hall](https://www.dpm.org.cn/Uploads/File/2023/02/15/u63ec3cb1a5b6d.pdf#page=8) and [Qianlong Garden](https://www.metalocus.es/en/news/selldorf-architects-interpretation-center-will-open-public-first-time-a-palace-forbidden-city).

Ten fixed views each, UE 5.8 hardware RT, 1920 × 1080, DLSS Quality, frame generation off and a 30 FPS cap. The T48 control held 30 FPS with 10.29 ms median GPU time. T53 measured 29.1 FPS and 10.75 ms. Active time was 104.46 s including plan 1.71 s, cut 3.79 s, map export 2.29 s, transfer 1.77 s, import 16.51 s and capture including startup 78.39 s. Allow another 13.02 s for the independent mask audit. It confirmed 84 fitted charts, 1,500,240 active samples, no changes to the other 1,188 cuts or their pixels and no movement in the UVs. Two earlier launches stopped on competing work after 2.34 s and 20.50 s. Queue time, checks and those aborted launches are excluded from the active result.

## T56 · Pressed joints in the main hall

Use [Aevum 1b2b9fc](https://github.com/SherimaX/Aevum/tree/1b2b9fc/stone-fast/quarry) and the T53 floor source. Run `pressed_joints.py --source $installed --survey $survey --out $fresh`. Reimport FloorLarge with `chenghuai_round.py part=FloorLarge`. Reuse a fitted installation on the same device to avoid changing the last digit of unaffected samples. Recheck the current geometry with `paving.py --saved windows/Saved --family FloorLarge --source windows/SourceArt/Aevum/FloorLarge`.

The [Beijing repair specification](https://wwj.beijing.gov.cn/bjww/resource/cms/article/363732/655814/2018081316261092764.pdf#page=43) gives the lampblack and tung oil mix. [The setting sequence](https://wwj.beijing.gov.cn/bjww/resource/cms/article/363732/552295/2018011517345443015.pdf#page=72) explains why each adjacent upper edge must receive the same paste as the body of the joint. All 366 fired bricks, their contacts and the three setting beds retain their original geometry. The colour atlas changes at 6,849,830 texels including edge padding. The UVs, heights, roughness, normals, mineral fractions and optics maps are unchanged.

Fixed reference views included [Fengxian Hall](https://www.dpm.org.cn/Uploads/File/2023/02/15/u63ec3cb1a5b6d.pdf#page=8) and a [close study at the Eastern Qing Tombs](https://xinwen.bjd.com.cn/content/s64d9a2c3e4b04df03a11dd25.html). By eye the floor rose from 7.2 to 7.5/10. The doorway reflection now crosses the pavement without a bright lattice under the altar. The seam gets very faint in deep shade. The tomb reference shows a much lighter mix. Two sampled horizontal runs in the overhead view show median bright-edge contrast dropping from 113 and 126.5 to 4 and 4 on the 8-bit display scale. This is an image diagnostic.

Thirteen views each, 1920 × 1080 with hardware RT, DLSS Quality, frame generation off and a 30 FPS cap. The control measured 29.2 FPS with 12.96 ms GPU time. The accepted pass measured 29.7 FPS with 13.05 ms. The GPU peak observed on the accepted pass was 171.5 W and 51 °C. A Streamline feature update reported 0xbad00002 at startup. The log subsequently recorded the DLSS Quality path and ray reconstruction. No ray-tracing pipeline fallback occurred within 20 frames of a shot.

The active trial took 102.64 s. This includes 3.86 s warm device fitting and output, 1.38 s transfer, 14.07 s import and 83.33 s launch and capture. The control took 86.31 s. The wait for an idle GPU and three abandoned starts added about 15 minutes. On CPU the faster encoder reduced a repeat to 4.97 s for planning, sampling and exporting, down from 50.43 s for a full CPU cut. A final CUDA replay with the faster encoder took 2.75 s. The two encoders generated identical files. The wing's baked geometry and both map files passed the separate hash check.
