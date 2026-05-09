# Battle City AI - Tank 1990 Remake with AI Systems

An educational arcade game implementing multiple AI algorithms (BFS, Greedy, A*, Minimax) through visually distinct enemy tank behaviors.

## 🚀 Quick Start

### Requirements
- Python 3.9+
- Pygame

### Installation
```bash
cd battle_city
pip install pygame
```

### Running the Game
```bash
python3 main.py
```

---

## 🎮 How to Play

### Goal
Defend your Eagle base from enemy tanks while destroying them to progress through waves.

### Player Controls
```
↑ / W          - Move Up
↓ / S          - Move Down
← / A          - Move Left
→ / D          - Move Right
SPACE / ENTER  - Shoot
P              - Pause/Resume
ESC            - Pause Menu
R              - Restart Game (Game Over)
```

### HUD (Top of Screen)
- **HP**: Your tank's health (3 HP max)
- **Lives**: Remaining lives
- **Score**: Points earned
- **Level**: Current level/wave
- **Enemies**: Count of remaining enemies

### Minimap (Bottom Right)
- **Blue Dot**: Your tank (player)
- **Orange Dots**: Basic/Fast/Armor enemy tanks
- **Purple Dot**: Boss tank (final battle)

---

## 🎯 Gameplay Elements

### Tile Types
- **Empty Space**: Safe to move and shoot through
- **Brick Walls** (tan): Destructible by bullets
- **Steel Walls** (gray): Indestructible
- **Water** (blue): Blocks all tanks
- **Forest** (green): Allows tank hiding/invisibility
- **Eagle Base** (yellow): Your base - protect it!

### Tank Health System
- You start with **3 HP**
- Each enemy hit removes **1 HP**
- Eagle destruction = **Game Over**
- Destroying all enemies = Progress to next wave
- Survive all waves = Boss battle

### Scoring System
- **+5 pts**: Destroy brick wall
- **+50 pts**: Destroy Basic Tank (BFS)
- **+120 pts**: Destroy Armor Tank (A*)
- **+500 pts**: Defeat Boss Tank (Minimax)

---

## 🤖 Enemy AI Types

### 1. Basic Tank (BFS - Breadth First Search)
- **Appearance**: Orange tank
- **Behavior**: Slowly calculates shortest path to Eagle
- **Movement**: Predictable, methodical
- **Speed**: Slow
- **Strategy**: Find optimal path, recalculates every 3 seconds
- **Learning**: BFS explores all possibilities at each depth level

### 2. Fast Tank (Greedy Best-First Search)
- **Appearance**: Red tank with trail effect
- **Behavior**: Aggressively rushes Eagle using heuristic
- **Movement**: Fast and unpredictable
- **Speed**: Very Fast
- **Strategy**: Always moves toward Eagle using Manhattan distance, may get stuck
- **Learning**: Greedy ignores costs, can fail in complex mazes

### 3. Armor Tank (A* Search)
- **Appearance**: Dark green tank
- **Behavior**: Smart cost-aware navigation, strategic cover-seeking
- **Movement**: Calculated and deliberate
- **Speed**: Medium
- **Strategy**: Uses cost-aware pathfinding, seeks steel walls for cover after damage
- **Learning**: A* balances direct path vs actual costs, retreats when damaged

### 4. Boss Tank (Minimax with Alpha-Beta Pruning)
- **Appearance**: Large purple tank
- **Behavior**: Strategic combat patterns with 3 phases
- **Speed**: Medium-Fast
- **Strategy**: 
  - Phase 1 (HP 10-7): Aggressive approach
  - Phase 2 (HP 6-3): Balanced strategy
  - Phase 3 (HP 2-1): Maximum aggression
- **Learning**: Minimax predicts consequences of moves, uses pruning for efficiency

---

## 🎨 Visual Feedback

### Combat Effects
- **Recoil**: Tanks kick backward slightly when shooting
- **Glow Effects**: Bullets have glowing trails
- **Explosions**: Visual feedback on impact
- **Health Bars**: Enemy health displayed above tanks
- **Labels**: Tank type identifier ("BFS", "Greedy", "A*", "Boss")

### UI/Menu System
- **Start Menu**: Press Enter to begin
- **Pause Menu**: Press P or ESC to pause
- **Game Over Screen**: Shows final score and restart option
- **Level Transitions**: Visual feedback on wave progression

---

## 🔍 Debug & Educational Features

Press these keys to enable AI visualization:

```
F1  - Toggle BFS Path Visualization
F2  - Toggle A* Path Visualization
F3  - Toggle Greedy Heuristic Display
F4  - Show Minimax Stats (Boss AI analysis)
F5  - Toggle Collision Debug Mode

Debug Overlays Show:
- Current tank algorithm
- Pathfinding visualization
- Heuristic values
- Node exploration stats
- Performance metrics
```

### Algorithm Panel (Always Visible in Debug)
- FPS Counter
- Current game mode
- Pathfinding stats
- Performance timing

---

## 🏗️ Project Architecture

```
battle_city/
├── main.py                    # Entry point
├── game.py                    # Main game loop
├── settings.py                # Configuration (colors, speeds, scores)
├── constants.py               # Game constants
├── level_manager.py           # Level/wave loading
│
├── core/
│   ├── grid.py               # 26x26 tile grid system
│   ├── collision.py          # Collision detection & scoring
│   ├── renderer.py           # Pygame rendering system
│   ├── input_handler.py      # Keyboard input
│   └── state_manager.py      # Game state tracking
│
├── ai/
│   ├── bfs.py               # Breadth First Search
│   ├── greedy.py            # Greedy Best-First Search
│   ├── astar.py             # A* Pathfinding
│   ├── minimax.py           # Minimax with Alpha-Beta
│   └── heuristics.py        # Manhattan distance heuristics
│
├── tanks/
│   ├── base_tank.py         # Tank base class
│   ├── player_tank.py       # Player-controlled tank
│   ├── basic_tank.py        # BFS enemy tank
│   ├── fast_tank.py         # Greedy enemy tank
│   ├── armor_tank.py        # A* enemy tank
│   └── boss_tank.py         # Minimax boss tank
│
├── systems/
│   ├── bullets.py           # Bullet physics
│   ├── effects.py           # Explosion effects
│   ├── spawning.py          # Enemy wave spawning
│   ├── health.py            # HP tracking system
│   └── scoring.py           # Score calculation
│
├── maps/
│   ├── csp_map_generator.py # Map generation
│   ├── constraints.py       # CSP constraints
│   └── validator.py         # Map validation
│
├── ui/
│   ├── hud.py              # Heads-up display
│   ├── menus.py            # Menu system
│   ├── debug_overlay.py    # Debug visualization
│   └── transitions.py      # Screen transitions
│
└── utils/
    ├── helpers.py
    ├── path_utils.py
    └── logger.py
```

---

## 💡 AI Algorithm Explanations

### Breadth First Search (BFS)
- **Tank**: Basic Tank (Orange)
- **Used For**: Finding shortest path to Eagle
- **How It Works**: Explores all tiles at current distance before moving to next
- **Visibility**: Shows grid search with expanding rings
- **Speed**: Slow but guaranteed shortest path

### Greedy Best-First Search
- **Tank**: Fast Tank (Red)
- **Used For**: Quick heuristic-based movement
- **How It Works**: Always moves toward goal using Manhattan distance, ignores obstacles
- **Visibility**: Fast movement, often takes suboptimal paths
- **Speed**: Very fast but may fail in mazes

### A* Pathfinding
- **Tank**: Armor Tank (Dark Green)
- **Used For**: Cost-aware strategic navigation
- **How It Works**: Balances actual path cost + estimated remaining distance
- **Visibility**: Seeks cover, retreats when damaged
- **Speed**: Medium, optimal path considering costs

### Minimax with Alpha-Beta Pruning
- **Tank**: Boss Tank (Purple)
- **Used For**: Strategic combat decisions
- **How It Works**: Evaluates all possible moves, prunes branches that can't improve outcome
- **Visibility**: Adaptive difficulty across 3 phases
- **Speed**: Intelligent, phase-based difficulty

---

## 🎓 Educational Value

This project demonstrates:
1. **Graph Algorithms**: BFS explores graph of game state
2. **Heuristic Search**: Greedy uses Manhattan distance heuristic
3. **Optimal Pathfinding**: A* balances optimality with efficiency
4. **Game AI**: Minimax for adversarial decision making
5. **Constraint Satisfaction**: CSP for procedural map generation
6. **Software Architecture**: Modular, scalable game engine
7. **Real-time Systems**: Game loop, collision detection, physics

---

## 🎯 Gameplay Tips

### Defensive Strategy
- Stay behind steel walls
- Don't expose your Eagle
- Use corners for defense
- Destroy brick walls strategically

### Offensive Strategy
- Target weak AI first (Basic Tank is slow)
- Exploit Fast Tank's directness
- Anticipate Armor Tank's paths
- Prepare for Boss battle

### Wave Progression
- **Wave 1**: 2 Basic Tanks
- **Wave 2**: 1 Basic + 1 Fast Tank
- **Wave 3**: 1 Basic + 1 Fast + 1 Armor Tank
- **Boss Battle**: 1 Boss Tank with 10 HP

---

## 🐛 Known Limitations

- Audio not implemented (can be added as extension)
- Map generation uses preset configurations
- Boss battle is single encounter
- No multiplayer mode

---

## 📚 Viva/Demonstration Tips

**Show these capabilities:**
1. Run game and complete one full wave
2. Toggle F1 to show BFS pathfinding
3. Toggle F2 to show A* cost-awareness
4. Point out visual differences in tank behaviors
5. Show debug overlay with FPS and algorithm info
6. Explain scoring system and wave progression
7. Demonstrate pause menu and state management

---

## 🔧 Configuration

Edit `settings.py` to adjust:
- `TILE_SIZE`: Grid cell size
- `SCREEN_WIDTH/HEIGHT`: Game window dimensions
- `FPS`: Target frame rate
- `FAST_TANK_SPEED_TILES`: Speed tuning
- `ARMOR_TANK_SPEED_TILES`: Speed tuning
- Scoring values for enemies/walls
- Color schemes for UI

---

## 📝 Game States

- **Menu**: Initial state, press Enter to start
- **Playing**: Active gameplay
- **Paused**: Pause menu active
- **Transition**: Between waves
- **GameOver**: Final state, press R to restart

---

## 🚀 Future Extensions

Possible improvements:
- Sound effects (music + SFX)
- Particle effects (bullet trails, explosions)
- Power-ups (shields, rapid fire, etc.)
- Multiple difficulty levels
- Level editor
- Custom maps
- Local multiplayer
- Performance optimizations

---

## 📞 Support

For issues or questions:
1. Check debug overlay (F5) for collision info
2. Review AI state display
3. Check console output for error messages
4. Refer to code comments for architecture details

---

**Enjoy the game! 🎮**

*Built as an educational AI systems project demonstrating graph search algorithms through interactive gameplay.*
