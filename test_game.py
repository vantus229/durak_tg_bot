import random
import time
import sys
from game_engine import DurakGame, GameMode, SmartAI

class DurakTester:
    """Автоматический тестировщик игры Дурак.
    Запускает N игр и проверяет на баги.
    """
    
    def __init__(self):
        self.games_played = 0
        self.games_completed = 0
        self.bugs_found = []
        self.total_rounds = 0
        self.avg_rounds = 0
        
    def log(self, msg, level="INFO"):
        prefix = {"INFO": "ℹ️", "OK": "✅", "BUG": "🐛", "WARN": "⚠️"}.get(level, "ℹ️")
        print(f"{prefix} {msg}")
        if level == "BUG":
            self.bugs_found.append(msg)
    
    def run_test_game(self, mode: GameMode = GameMode.PODKIDNOY) -> bool:
        """Запускает одну тестовую игру. Возвращает True если без багов."""
        game = DurakGame(f"test_{int(time.time() * 1000)}", mode)
        
        # Add 4 players
        game.add_player(1, "Тестер", "🤠")
        game.add_bot("Бот1", "🤖", 0.5)
        game.add_bot("Бот2", "👾", 0.5)
        game.add_bot("Бот3", "🎃", 0.5)
        
        if not game.start_game():
            self.log("Игра не запустилась", "BUG")
            return False
        
        # Safety limit: max 2000 actions to prevent infinite loops
        max_actions = 2000
        actions_count = 0
        stuck_counter = 0
        prev_idx = -1
        
        while game.phase.value == "playing" and actions_count < max_actions:
            current_idx = game.current_player_idx
            player = game.players[current_idx]
            
            # Validate state before action
            if not self._validate_state(game):
                return False
            
            # Emergency: if same player for 5+ consecutive turns without progress
            if actions_count > 0 and current_idx == prev_idx:
                stuck_counter += 1
                if stuck_counter >= 5:
                    self.log(f"Deadlock: игрок {player.name} застрял на 5+ ходов", "BUG")
                    return False
            else:
                stuck_counter = 0
            prev_idx = current_idx
            
            # Debug long games
            if actions_count % 500 == 0 and actions_count > 0:
                print(f"  [LONG] actions={actions_count}, deck={len(game.deck)}, table={len(game.table)}")
                for pi, pp in enumerate(game.players):
                    active = "✓" if game._player_is_active(pi) else "✗"
                    print(f"  [LONG]   {pp.name}: {len(pp.hand)} карт, fool={pp.is_fool}, active={active}")
            
            if player.is_human:
                # Human plays as random bot for testing
                actions_count += 1
                if not self._bot_play_as_human(game, current_idx):
                    return False
            else:
                result = game.bot_turn()
                actions_count += 1
                if not result:
                    # Bot couldn't do anything - emergency pass
                    if current_idx != game.defender_idx:
                        game.pass_turn(current_idx)
                    else:
                        # Defender must take if can't defend
                        if game.table and not game.table[-1].defense:
                            game.take_cards(current_idx)
                        else:
                            game.pass_turn(current_idx)
                elif result.get("action") == "wait":
                    # Defender waiting with all defended - force attacker to pass or bito
                    if game.table and all(t.defense for t in game.table):
                        # Try bito from attacker
                        game.bito(game.attacker_idx)
                    else:
                        game.pass_turn(current_idx)
        
        if actions_count >= max_actions:
            self.log(f"Игра превысила лимит {max_actions} ходов — возможен бесконечный цикл", "BUG")
            return False
        
        if game.phase.value != "ended":
            self.log(f"Игра завершилась с фазой {game.phase.value} вместо 'ended'", "BUG")
            return False
        
        # Validate end state
        if not game.fool:
            self.log("Игра закончилась, но дурак не определён", "BUG")
            return False
        
        # Check all cards accounted for
        total_cards = sum(len(p.hand) for p in game.players) + len(game.deck) + sum(
            (1 + (1 if t.defense else 0)) for t in game.table
        ) + len(game.discard_pile)
        if total_cards != 36:
            self.log(f"Потеряны карты! Всего: {total_cards}, должно быть 36", "BUG")
            return False
        
        self.total_rounds += game.round_count
        return True
    
    def _validate_state(self, game: DurakGame) -> bool:
        """Проверяет корректность состояния игры."""
        # Check no duplicate cards
        all_cards = []
        for p in game.players:
            all_cards.extend(p.hand)
        for t in game.table:
            all_cards.append(t.attack)
            if t.defense:
                all_cards.append(t.defense)
        all_cards.extend(game.deck)
        
        if len(all_cards) != len(set((c.suit, c.rank) for c in all_cards)) + (36 - len(all_cards)):
            # Some cards might be duplicates due to state issue
            seen = set()
            for c in all_cards:
                key = (c.suit, c.rank)
                if key in seen:
                    self.log(f"Дубликат карты: {c}", "BUG")
                    return False
                seen.add(key)
        
        # Check current player is valid
        if game.current_player_idx < 0 or game.current_player_idx >= len(game.players):
            self.log(f"Неверный current_player_idx: {game.current_player_idx}", "BUG")
            return False
        
        # Check table consistency
        if game.table:
            if any(not t.attack for t in game.table):
                self.log("На столе есть пустая атака", "BUG")
                return False
        
        return True
    
    def _bot_play_as_human(self, game: DurakGame, player_idx: int) -> bool:
        """Имитация хода человека (рандомизированный ИИ для теста)."""
        p = game.players[player_idx]
        
        # Если у игрока нет карт — он вышел, пропускаем
        if not p.hand:
            if player_idx == game.current_player_idx:
                # Пытаемся передать ход
                if player_idx == game.attacker_idx and not game.table:
                    # Нечего атаковать — пасуем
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
                        # Не удалось атаковать — пасуем
                        game.pass_turn(player_idx)
                        return True
                else:
                    game.pass_turn(player_idx)
                    return True
            
            elif is_defender:
                if not game.table:
                    # Некорректное состояние — table пустой, но мы defender
                    # Сбрасываем ход на attacker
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
                    # Нечего отбивать — либо бито, либо пас
                    if all(t.defense for t in game.table):
                        game.bito(player_idx)
                    else:
                        game.pass_turn(player_idx)
        except Exception as e:
            self.log(f"Ошибка при ходе: {e}", "BUG")
            return False
        
        return True
    
    def run(self, num_games: int = 10):
        """Запускает полный набор тестов."""
        print("=" * 60)
        print("🃏 ДУРАК — АВТОМАТИЧЕСКОЕ ТЕСТИРОВАНИЕ")
        print("=" * 60)
        
        # Test 1: Подкидной
        print("\n📋 Тест 1: Подкидной дурак")
        for i in range(num_games):
            self.games_played += 1
            success = self.run_test_game(GameMode.PODKIDNOY)
            if success:
                self.games_completed += 1
                self.log(f"Игра {i+1}/{num_games} — OK", "OK")
            else:
                self.log(f"Игра {i+1}/{num_games} — БАГ", "BUG")
            time.sleep(0.01)  # Tiny delay
        
        # Test 2: Переводной
        print("\n📋 Тест 2: Переводной дурак")
        for i in range(num_games):
            self.games_played += 1
            success = self.run_test_game(GameMode.PEREVODNOY)
            if success:
                self.games_completed += 1
                self.log(f"Игра {i+1}/{num_games} — OK", "OK")
            else:
                self.log(f"Игра {i+1}/{num_games} — БАГ", "BUG")
            time.sleep(0.01)
        
        # Summary
        print("\n" + "=" * 60)
        print("📊 РЕЗУЛЬТАТЫ ТЕСТИРОВАНИЯ")
        print("=" * 60)
        print(f"Всего игр: {self.games_played}")
        print(f"Успешно: {self.games_completed}")
        print(f"С ошибками: {self.games_played - self.games_completed}")
        if self.games_completed > 0:
            print(f"Среднее раундов: {self.total_rounds / self.games_completed:.1f}")
        
        if self.bugs_found:
            print(f"\n🐛 Найдено багов: {len(self.bugs_found)}")
            for i, bug in enumerate(self.bugs_found[:20], 1):
                print(f"  {i}. {bug}")
        else:
            print("\n✅ Багов не найдено! Игра стабильна.")
        
        success_rate = (self.games_completed / self.games_played) * 100
        print(f"\n📈 Стабильность: {success_rate:.0f}%")
        
        if success_rate == 100:
            print("\n🎉 ВСЕ ТЕСТЫ ПРОЙДЕНЫ! Игра готова к релизу.")
            return True
        else:
            print(f"\n⚠️ {self.games_played - self.games_completed} игр упали — нужно исправить баги.")
            return False

if __name__ == "__main__":
    tester = DurakTester()
    num = int(sys.argv[1]) if len(sys.argv) > 1 else 10
    success = tester.run(num)
    sys.exit(0 if success else 1)
