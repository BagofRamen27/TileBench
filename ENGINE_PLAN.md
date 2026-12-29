# Engine plan

Each fixed slot occupies [x,x+2) × [y,y+2) in half-tile units on layer z.
Any positive area intersection higher up blocks. An adjacent same-layer
vertical edge sharing positive length blocks that side. Corners do nothing.
Static blocker bit sets intersect an immutable live mask. IDs index slots
independently of face assignment. Built-in layouts have full support.
Seeded construction pairs geometrically removable slots before assigning
shuffled matches. Replay validates every step before discarding the witness.
