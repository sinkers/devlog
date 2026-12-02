---
title: "Yard layouts that know what connects to what: 50 MW of GB300 plant from an ontology"
subtitle: "Write what connects to what once, and let the engine pair, route and cost the cable and pipe for every layout it tests"
tags: [Data Centers, Electrical Engineering, Optimization, Python, Open Source]
canonical: https://sinkers.github.io/devlog/2026/12/03/site-placement-ontology/
hero: ../../images/2026-12-03-site-placement-ontology/hero.png
hero_alt: "Plan of a synthetic 50 MW data centre yard: a rectangular hall with rows of power trains, transformers and generators along both long walls, dry cooler groups and pump plants on the short walls, and dimensioned arrows marking the worst pair for each clearance rule"
---

Laying out the yard around a data hall is a lot of plant with a lot of
constraints: transformers, generators and power trains on clearances from
the hall and each other, dry coolers and chillers kept away from generator
exhaust, delivery routes and service access kept clear. Every move changes
how much cable and pipe the site needs.

[site-placement](https://github.com/sinkers/sd-dc/tree/082680d2e684f5a9f5861cb02666a8acdb3ff29f/site-placement)
tests a layout against a rule list and costs the cable and pipe it needs.
What connects to what is now written once, as an ontology: "transformer 1:1
power train", "dry cooler N:1 pump plant". The engine pairs plant for every
layout it tests, then routes and costs the links. Delete a generator and the
layout fails with `PT-N7 has no Generator`.

On a synthetic 50 MW GB300 yard (370 racks at 135 kW, 124 pieces of plant,
172 links generated per layout), a search took the LV feeder copper from
274.7 t to 85.1 t and the cooling pipe from 1,089 m to 972 m, with all 14
rules passing.

The full write-up covers the electrical and mechanical views of the
ontology, the three layouts compared, how I re-ran and checked the figures,
a counting mistake in my own README, and the limits: no redundancy check,
no pipe hydraulics, and a search that finds a good layout, not a proven
best one.
