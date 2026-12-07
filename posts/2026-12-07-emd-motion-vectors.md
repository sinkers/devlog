---
title: "Travel or sway: reading motion vectors and keyframes from camera streams"
project: cvkit
repos: [cvkitio/edge]
canonical: https://sinkers.github.io/devlog/2026/12/07/emd-motion-vectors/
hero: ../images/2026-12-07-emd-motion-vectors/mv-examples.jpg
hero_alt: "Two frames from an outdoor camera with motion-vector classes drawn: in the morning a person walking right is covered in green travel cells; at night under IR the frame is covered in random arrows and scattered jitter and sway cells, and nothing travels in the box on a parked car"
channels: [devlog, medium]
summary: "The H.264 motion vectors cameras already compute separate things that travel from things that sway. On one night of outdoor clips, 10 people scored 0.47-0.97 and 46 IR re-detections of parked cars at most 0.28. Keyframes on these cameras carry no scene-change signal. It now runs in shadow on the Pi, and each camera's scene becomes context for the bandits."
---

# Travel or sway: reading motion vectors and keyframes from camera streams

cvkit's motion gate reads only the size of each compressed frame ([the gate post](/devlog/2026/12/07/emd-gate/)).
Outdoors, trees in wind and insects under IR make frames as big as a person does. This post covers
two more things already in the bitstream: the keyframes and the encoder's motion vectors.

## Keyframes
Frame size says that something changed, not what or where. Two other things are already in the
bitstream, so I looked at both.

An encoder can insert an IDR when the scene changes, which would make the
IDR's timing a free scene-change detector. On these cameras it doesn't happen: all 7 send IDRs on a
fixed schedule (Axis every 1.00 s, Hikvision 2.00 s, Tapo 2.03 s), and no IDR was inserted early in
any clip. IDR size doesn't track activity either. The picture inside an IDR is still useful. Decoding
only the keyframes (one every 1-2 s) and comparing each with the previous one, cell by cell with SSIM,
puts a compact blob on a person in daylight. Cells that change all the time can be learned and masked:
those are the trees.

![Keyframe pairs from the Tapo: three night pairs where the red novel change is insect trails and web strands lit by the IR LEDs and the blue learned cells are the trees; three morning pairs where the red blob sits on the person and the dog](../images/2026-12-07-emd-motion-vectors/idr-examples.jpg)

At night, most of the change left after masking is insects and spider-web strands under the IR LEDs.
A size-and-shape rule flagged 33% of the Tapo's no-person pairs, so this stays a prototype.

## Motion vectors

The encoder has already worked out where each block moved, and that tells sway
from travel. Leaves, IR noise and insects go back and forth, so over a few seconds their vectors
cancel. A person or a car keeps going one way, so theirs add up. For each cell of a 32-column grid:

```
efficiency = |Σ motion vectors| / Σ |motion vector|      over 4 s
```

A straight line scores 1 and a branch swinging back scores near 0. The window has to be longer than
a branch's sway period, which is a few seconds. In my first try with 2 s windows, the background
beside a person on one camera scored as high as the person, and branches swinging one way for a whole
window are the likely reason. The camera's own movement (a mount shaking in wind) moves every block the same way,
so the median vector is subtracted from each frame first. Each active cell is then classed as:

- **travel:** efficiency at least 0.6 over 4 s
- **sway:** coherent within each 0.5 s chunk but cancelling over 4 s
- **jitter:** neither

Getting the vectors needs entropy decoding, so it isn't free like frame sizes.
[`motionvectors.py`](https://github.com/cvkitio/edge/blob/eacfff6fb54d768e12c17620f9408409e455573c/components/detect/cvkit_detect/motionvectors.py) decodes the
sub-stream only while the gate is open, with PyAV and libavcodec's `+export_mvs`, in its own thread.
On the Pi 5 that costs 2.0 ms a frame at 640×360 and 4.7-4.8 ms at 1024×768 and 1280×720.

![Two frames from the Tapo with the motion-vector classes drawn: in the morning a person walking right is covered in green travel cells with rightward arrows (and so is part of the lawn); at night under IR the frame is covered in random arrows, scattered jitter and sway cells, and nothing travels in the box on the parked car](../images/2026-12-07-emd-motion-vectors/mv-examples.jpg)

I scored the box of every event in the saved clips of 6 December (two outdoor cameras, one night and
morning) with [`mv_replay.py`](https://github.com/cvkitio/edge/blob/eacfff6fb54d768e12c17620f9408409e455573c/components/detect/tools/mv_replay.py), keeping each event's best second:

![Best box efficiency per event: 10 people between 0.47 and 0.97, 9 of them above 0.74; 46 night re-detections of parked cars between 0.13 and 0.28; 6 daytime vehicles between 0.32 and 0.57](../images/2026-12-07-emd-motion-vectors/mv-scores.png)

On this data, a line at 0.45 keeps all 10 people and none of the 46 IR re-detections of parked cars.
That is a sample of 10, from one site and
one night, so it doesn't justify a threshold yet. The overlay also shows where it breaks: large flat
areas such as the lawn in the morning frame can pick up the vectors of something moving beside them.
So the per-box score is the useful number, not the size of the travel blob.

It runs in shadow mode now
([commit eacfff6](https://github.com/cvkitio/edge/commit/eacfff6fb54d768e12c17620f9408409e455573c)).
It changes no decision. Its scores are reported in four places:

- **Event start** carries an `mv` block for the box as it qualified.
- **Event end** carries the best score over the event's life.
- **Each gate close** carries an episode summary.
- **The heartbeat** carries the camera's sway map: the share of the frame that keeps swaying.

In its first night, the Tapo's sway map reads 19% of the frame and an indoor Axis camera's reads 0%.

## Scenes as context

The sway map is the start of something larger. The fixed cameras look at the same scene for years, so
a description of that scene belongs in the context the decision engine's bandits see. A camera with
trees will be busy whenever it's windy. A warehouse camera sees light change slowly through the day.
A road camera sees traffic all day, so motion there is normal. Each needs a different technique, and
the technique itself becomes an arm the bandit picks:

| Scene | Learned from the stream | Likely best technique |
|---|---|---|
| Trees in view | sway map, duty against wind gust | the motion-vector vote, relearn |
| Indoor, slow light change | gate duty by hour, quiet floor drift | quiet-floor rule plus relearn |
| Traffic | constant travel cells along lanes | track-level rules: only unusual tracks matter |
| Night IR | jitter share, IR switch times | keyframe change map with masks, appearance check |

A static part (indoor or outdoor, the share of the frame that is vegetation, road, path or sky, the
lighting, the mount angle) can come from a vision-language model at install, checked by the owner and
redone each season. The learned part comes from the stream, as above. A new camera with trees then
starts from what other tree cameras learned, not from zero.

The other half is evaluation. A bandit only sees the reward of the technique it picked. Because the
clips and gate traces are kept, every technique can be re-run on the same recorded segment offline, and
then every technique's reward is known. `gate_replay.py`, `replay_clips.py` and `mv_replay.py` each do
this for one stage. The next step is one replay bench that runs all of them on a segment and tags the
results with the scene profile.

## Limits

- Ten people and 46 parked-car re-detections, from one site and one night. The 0.45 line is a lead,
  not a threshold.
- H.265 cameras get no scores: libavcodec exports motion vectors only for H.264.
- It costs a decode of the sub-stream while the gate is open: 2-5 ms a frame on the Pi 5.
- The keyframe change map is a prototype; insects and web strands at night still look like change.
- Nothing here changes a decision yet. The shadow scores from production decide whether it becomes a
  vote in the gate.
