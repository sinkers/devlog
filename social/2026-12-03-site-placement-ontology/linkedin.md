I've been building a tool that lays out data centre yard plant (transformers, generators, power trains, dry coolers, chillers) and tests each layout against a rule list: clearances, access routes, fence setbacks.

This week's change: what connects to what is written once, as an ontology. "Transformer 1:1 power train", "dry cooler N:1 pump plant". The engine pairs the plant for every layout it tests, then routes and costs the cable and pipe. Remove a generator and the layout fails with "PT-N7 has no Generator".

On a synthetic 50 MW GB300 site (370 racks at 135 kW, 124 pieces of plant, 172 links generated per layout), a search took the LV feeder copper from 274.7 t to 85.1 t and the cooling pipe from 1,089 m to 972 m, with all 14 rules passing.

What it doesn't do yet: check redundancy, or size the pipework for flow. Write-up, code and limits in the first comment.

First comment: https://sinkers.github.io/devlog/2026/12/03/site-placement-ontology/
Image: images/2026-12-03-site-placement-ontology/layouts-a-c.png
