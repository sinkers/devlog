---
title: "Motion detection without decoding: watching cameras by frame size"
subtitle: "One Raspberry Pi decides which of many cameras to decode by reading only compressed frame sizes: 98% of moving objects at 17% AI-chip time indoors, and what trees did to it"
tags: [Computer Vision, Video Analytics, Raspberry Pi, Edge Computing, Open Source]
canonical: https://sinkers.github.io/devlog/2026/12/07/emd-gate/
hero: ../../images/2026-12-07-emd-gate/hero.png
hero_alt: "Three strip charts of compressed frame sizes from a quiet indoor camera, a busy indoor camera and an outdoor camera with trees, with shading where the motion gate is open"
---

Running YOLO on every frame of every security camera is the expensive way to find the few seconds
that matter. cvkit decides which cameras are worth decoding by reading only the size of each
compressed frame, before a single pixel is decoded. This is how that works, how it was tuned against
what YOLO saw, and how false positives (trees, parked cars at night) are filtered after it.
