# Engine plan

Each fixed slot occupies [x,x+2) × [y,y+2) in half-tile units on layer z.
Any positive area intersection higher up blocks. An adjacent same-layer
vertical edge sharing positive length blocks that side. Corners do nothing.
Static blocker bit sets intersect an immutable live mask. IDs index slots
independently of face assignment. Built-in layouts have full support.
Seeded construction pairs geometrically removable slots before assigning
shuffled matches. Replay validates every step before discarding the witness.

Version 2 chooses separated open slots across all layers and retries if a
removal order gets stuck. It then groups two compatible moves per class,
requiring separation for all six combinations among the four slots. The
original order remains the verification path. The generator allows 256
paths and 16 grouping attempts per completed path before reporting failure.
