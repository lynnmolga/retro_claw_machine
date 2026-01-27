# 🧸 Retro Claw Machine

A pastel pixel arcade experience full of squishy plushies and cozy vibes.

🎮 Play it here: https://lmnop1.itch.io/retro-claw-machine 🎮

<img src="https://github.com/user-attachments/assets/7aa9ec8c-36ea-4579-8e2a-cd8b123e3272" width="25%" />



## Technical Implementation
While the game feels simple and cozy, I focused on several core programming challenges to make the arcade mechanics feel authentic:

#### 1. The Claw State Machine
The claw logic is managed via a Finite State Machine (FSM). This ensures that the claw cannot move sideways while dropping or grab while it's already holding an item.

#### 2. Collision & "The Slip" Logic
Instead of a simple "touch to win" mechanic, I implemented a system that balances precision with arcade-style unpredictability:

  * Targeted Sensitivity: Collision offsets ensure prizes are only caught by the bottom center of the claw.

  * The Random Factor: A 70% probability check determines if a plushie stays secure or "slips" mid-transit to simulate arcade frustration.

#### 3. Web Porting
Since Pygame is natively a desktop library, I used pygbag to cross-compile the Python code into WebAssembly (WASM). This converted the project into a browser-ready HTML version for itch.io.
 
 ## Tech Stack
Language: Python 3.x

Library: Pygame

Deployment: Pygbag
