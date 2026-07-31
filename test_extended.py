import random
import time
import sys
from game_engine import DurakGame, GameMode, SmartAI

class DurakTesterExtended:
    def __init__(self):
        self.games_played = 0
        self.games_completed = 0
        self.bugs_found = []
        self.total_rounds = 0
        self.long_games = []
        
    def log(self, msg, level="INFO"):
        prefix = {"INFO": "ℹ️", "OK": "✅", "BUG": "🐛", "WARN": "⚠️"}.get(level, "ℹ️")
        print(f"{prefix} {msg}")
        if level == "BUG":
            self.bugs_found.append(msg)
    
    def run_test_game(self, mode: GameMode = GameMode.PODKIDNOY, max_actions=2000):
        game = DurakGame(f"test_{int(time.time() * 1000)}", mode)
        game.add_player(1, "Тестер", "🤠")
        game.add_bot("Бот1", "🤖", 0.5)
        game.add_bot("Бот2", "👾", 0.5)
        game.add_bot("Бот3", "🎃", 0.5)
        game.start_game(1)
        
        actions = 0
        last_table_state = None
        stuck_count = 0
        
        while game.state.phase.name != "ENDED" and actions < max_actions:
            state = game.get_state(1)
            
            # Check for stuck state
            table_key = str(state.table)
            if table_key == last_table_state:
                stuck_count += 1
                if stuck_count > 10:
                    self.log(f"STUCK: Same table state for {stuck_count} turns", "BUG")
                    return False, actions, "stuck"
            else:
                stuck_count = 0
                last_table_state = table_key
            
            # Check for infinite loop signs
            if actions > 1000 and state.deck_count == 0:
                active = [p for p in state.players if p.card_count > 0 and not p.is_fool]
                if len(active) == 2:
                    # Check if same 2 players keep passing
                    pass
            
            if state.current_player_idx == 0:
                result = game._bot_play_as_human(1)
            else:
                result = game.bot_turn(state.current_player_idx)
            
            if result is None:
                break
            
            if not result.success and result.message == "No valid action":
                self.log(f"Player {state.current_player_idx} stuck: {state.to_dict()}", "BUG")
                return False, actions, "no_valid_action"
            
            actions += 1
        
        if actions >= max_actions:
            state = game.get_state(1)
            active = [p for p in state.players if p.card_count > 0 and not p.is_fool]
            self.log(f"LONG: {actions} actions, {len(active)} active players", "WARN")
            self.long_games.append({
                "actions": actions,
                "mode": mode.name,
                "active_players": len(active),
                "deck": state.deck_count,
                "table": len(state.table),
                "players": [(p.name, p.card_count, p.is_fool) for p in state.players]
            })
            return False, actions, "timeout"
        
        return True, actions, "ok"
    
    def run_suite(self, num_games=50):
        print("=" * 60)
        print("🃏 ДУРАК — РАСШИРЕННОЕ ТЕСТИРОВАНИЕ (50 игр)")
        print("=" * 60)
        
        modes = [GameMode.PODKIDNOY, GameMode.PEREVODNOY]
        
        for mode in modes:
            print(f"\n📋 Режим: {mode.name}")
            mode_ok = 0
            mode_bugs = 0
            
            for i in range(num_games // 2):
                self.games_played += 1
                ok, actions, reason = self.run_test_game(mode)
                
                if ok:
                    mode_ok += 1
                    self.games_completed += 1
                    print(f"✅ Игра {i+1}/{num_games//2} — OK ({actions} ходов)")
                else:
                    mode_bugs += 1
                    print(f"🐛 Игра {i+1}/{num_games//2} — {reason} ({actions} ходов)")
            
            print(f"📊 {mode.name}: {mode_ok}/{num_games//2} успешно ({mode_bugs} багов)")
        
        print("\n" + "=" * 60)
        print("📊 РЕЗУЛЬТАТЫ")
        print("=" * 60)
        print(f"Всего игр: {self.games_played}")
        print(f"Успешно: {self.games_completed}")
        print(f"С ошибками: {len(self.bugs_found)}")
        print(f"Стабильность: {self.games_completed/self.games_played*100:.1f}%")
        
        if self.long_games:
            print(f"\n🐛 Долгие игры (>{2000} ходов): {len(self.long_games)}")
            for g in self.long_games[:3]:
                print(f"   {g['mode']}: {g['actions']} ходов, {g['active_players']} активных")
                for name, cards, fool in g['players']:
                    print(f"     {name}: {cards} карт, fool={fool}")
        
        if self.bugs_found:
            print(f"\n🐛 Все баги:")
            for bug in self.bugs_found[:10]:
                print(f"   - {bug}")
        
        return self.games_completed / self.games_played

if __name__ == "__main__":
    tester = DurakTesterExtended()
    success_rate = tester.run_suite(50)
    sys.exit(0 if success_rate >= 0.9 else 1)
