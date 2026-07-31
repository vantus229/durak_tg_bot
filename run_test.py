#!/usr/bin/env python3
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
    
    def _validate_state(self, game: DurakGame) -> bool:
        all_cards = []
        for p in game.players:
            all_cards.extend(p.hand)
        for t in game.table:
            all_cards.append(t.attack)
            if t.defense:
                all_cards.append(t.defense)
        all_cards.extend(game.deck)
        all_cards.extend(game.discard_pile)
        
        seen = set()
        for c in all_cards:
            key = (c.suit, c.rank)
            if key in seen:
                self.log(f"Дубликат карты: {c}", "BUG")
                return False
            seen.add(key)
        
        if game.current_player_idx < 0 or game.current_player_idx >= len(game.players):
            self.log(f"Неверный current_player_idx: {game.current_player_idx}", "BUG")
            return False
        
        if game.table and any(not t.attack for t in game.table):
            self.log("На столе есть пустая атака", "BUG")
            return False
        
        return True
    
    def _bot_play_as_human(self, game: DurakGame, player_idx: int) -> bool:
        p = game.players[player_idx]
        if not p.hand:
            if player_idx == game.current_player_idx:
                if player_idx == game.attacker_idx and not game.table:
                    game.pass_turn(player_idx)
                elif player_idx == game.defender_idx and game.table:
                    game.take_cards(player_idx)
                else:
                    game.pass_turn(player_idx)
            return True
        
        brain = SmartAI(player_idx)
        brain.aggressive = random.uniform(0.3, 0.7)
        
        is_attacker = (player_idx == game.attacker_idx)
        is_defender = (player_idx == game.defender_idx)
        is_helper = (not is_attacker and not is_defender)
        
        try:
            if is_attacker or is_helper:
                idx, card = brain.choose_attack_card(game.players[player_idx].hand, game.table, game.game_mode)
                if idx >= 0 and idx < len(p.hand):
                    success, msg = game.attack(player_idx, idx)
                    if success:
                        return True
                    else:
                        game.pass_turn(player_idx)
                        return True
                else:
                    game.pass_turn(player_idx)
                    return True
            
            elif is_defender:
                if not game.table:
                    game.current_player_idx = game.attacker_idx
                    return True
                if game.table[-1].defense is None:
                    attack = game.table[-1].attack
                    idx, card = brain.choose_defense_card(game.players[player_idx].hand, attack)
                    if idx >= 0 and idx < len(p.hand):
                        game.defend(player_idx, idx)
                    else:
                        game.take_cards(player_idx)
                else:
                    if all(t.defense for t in game.table):
                        game.bito(player_idx)
                    else:
                        game.pass_turn(player_idx)
        except Exception as e:
            self.log(f"Ошибка при ходе: {e}", "BUG")
            return False
        
        return True
    
    def run_test_game(self, mode: GameMode = GameMode.PODKIDNOY, max_actions=2000):
        game = DurakGame(f"test_{int(time.time() * 1000)}", mode)
        game.add_player(1, "Тестер", "🤠")
        game.add_bot("Бот1", "🤖", 0.5)
        game.add_bot("Бот2", "👾", 0.5)
        game.add_bot("Бот3", "🎃", 0.5)
        
        if not game.start_game():
            self.log("Игра не запустилась", "BUG")
            return False, 0, "start_failed"
        
        actions = 0
        prev_cards_in_play = -1
        prev_table_len = -1
        prev_deck_len = -1
        no_progress_count = 0
        prev_table_len = -1
        prev_deck_len = -1
        no_progress_count = 0
        
        while game.phase.value == "playing" and actions < max_actions:
            current_idx = game.current_player_idx
            player = game.players[current_idx]
            
            if not self._validate_state(game):
                return False, actions, "invalid_state"
            
            # Progress detection: if total cards in play haven't changed for 30 turns, stuck
            cards_in_play = sum(len(p.hand) for p in game.players) + len(game.table) * 2
            if cards_in_play == prev_cards_in_play:
                no_progress_count += 1
                if no_progress_count >= 30:
                    self.log(f"STUCK: No progress for {no_progress_count} turns", "BUG")
                    return False, actions, "deadlock"
            else:
                no_progress_count = 0
                prev_cards_in_play = cards_in_play
            
            if actions % 500 == 0 and actions > 0:
                print(f"  [LONG] actions={actions}, deck={len(game.deck)}, table={len(game.table)}")
                for pi, pp in enumerate(game.players):
                    active = "✓" if not pp.is_fool else "✗"
                    print(f"  [LONG]   {pp.name}: {len(pp.hand)} карт, fool={pp.is_fool}, active={active}")
            
            if player.is_human:
                actions += 1
                if not self._bot_play_as_human(game, current_idx):
                    return False, actions, "human_error"
            else:
                result = game.bot_turn()
                actions += 1
                if not result:
                    if current_idx != game.defender_idx:
                        game.pass_turn(current_idx)
        
        if actions >= max_actions:
            players = game.players
            active = [p for p in players if len(p.hand) > 0 and not p.is_fool]
            self.log(f"LONG: {actions} actions, {len(active)} active", "WARN")
            self.long_games.append({
                "actions": actions,
                "mode": mode.name,
                "players": [(p.name, len(p.hand), p.is_fool) for p in players]
            })
            return False, actions, "timeout"
        
        if game.phase.value != "ended":
            return False, actions, "not_ended"
        
        if not game.fool:
            return False, actions, "no_fool"
        
        total_cards = sum(len(p.hand) for p in game.players) + len(game.deck) + sum(
            (1 + (1 if t.defense else 0)) for t in game.table
        ) + len(game.discard_pile)
        if total_cards != 36:
            self.log(f"Потеряны карты! Всего: {total_cards}", "BUG")
            return False, actions, "cards_lost"
        
        self.total_rounds += game.round_count
        return True, actions, "ok"
    
    def run_suite(self, num_games=50):
        print("=" * 60)
        print("🃏 ДУРАК — РАСШИРЕННОЕ ТЕСТИРОВАНИЕ")
        print("=" * 60)
        
        for mode in [GameMode.PODKIDNOY, GameMode.PEREVODNOY]:
            print(f"\n📋 {mode.name}")
            ok_count = 0
            for i in range(num_games // 2):
                self.games_played += 1
                ok, actions, reason = self.run_test_game(mode)
                if ok:
                    ok_count += 1
                    self.games_completed += 1
                    print(f"✅ {i+1}/{num_games//2} — OK ({actions} ходов)")
                else:
                    print(f"🐛 {i+1}/{num_games//2} — {reason} ({actions} ходов)")
            print(f"📊 {mode.name}: {ok_count}/{num_games//2} OK")
        
        print("\n" + "=" * 60)
        print(f"Всего: {self.games_played} | OK: {self.games_completed} | Баги: {len(self.bugs_found)}")
        print(f"Стабильность: {self.games_completed/self.games_played*100:.1f}%")
        
        if self.long_games:
            print(f"\n🐛 Долгие игры: {len(self.long_games)}")
            for g in self.long_games[:3]:
                print(f"   {g['mode']}: {g['actions']} ходов")
                for name, cards, fool in g['players']:
                    print(f"     {name}: {cards} карт, fool={fool}")
        
        return self.games_completed / self.games_played

if __name__ == "__main__":
    tester = DurakTesterExtended()
    success_rate = tester.run_suite(50)
    sys.exit(0 if success_rate >= 0.9 else 1)
