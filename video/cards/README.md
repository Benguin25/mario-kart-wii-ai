# Explainer cards

Animated explainer cards for the video, made with Manim (Python).

- `style.py`: shared colours, fonts, background pattern and sound helper
- `rl_loop.py`: Explainer 1, reinforcement learning
- `memory.py`: Explainer 2, reading the game's memory
- `sees.py`: Explainer 3, what the AI sees (uses real frames in `../sees/`, processed the same way as DolphinScript.py)
- `curve.py`: training curve (real score + random-move share), transparent overlay; data in `../data/curve.json`
- `edit_cards.py`: timestamp cards with real check-in numbers, the time-skip card, the pause-menu gag
- `../sfx/`: original sound effects used by the cards (generated, no licensing needed)

Render a card at 1080p30:

    manim -qh --frame_rate 30 rl_loop.py RLLoop
    manim -qh --frame_rate 30 memory.py Memory
    manim -qh --frame_rate 30 sees.py Sees
    manim -qh --frame_rate 30 --transparent curve.py ScoreCurve
    manim -qh --frame_rate 30 edit_cards.py Stamp1 Stamp2 Stamp3 DayLater PauseMenu

Each sound cue prints its time (`CUE 5.43s whoosh`), which is used to line the card up with the voiceover.
Rendered videos are kept in `footage/cards/` (not committed to git).
