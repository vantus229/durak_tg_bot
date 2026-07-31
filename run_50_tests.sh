#!/bin/bash
cd /root/.openclaw/workspace/durak_tg_bot
python3 -c "
import test_game
# Run 50 games with detailed logging
test_game.NUM_GAMES = 50
test_game.MAX_ACTIONS = 500  # Shorter timeout for faster results
exec(open('test_game.py').read())
"
