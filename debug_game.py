import random
from game_engine import DurakGame, GameMode

# Запускаем одну игру с дебагом
game = DurakGame("debug_1", GameMode.PODKIDNOY)
game.add_player(1, "Тестер", "🤠")
game.add_bot("Бот1", "🤖", 0.5)
game.add_bot("Бот2", "👾", 0.5)
game.add_bot("Бот3", "🎃", 0.5)
game.start_game()

print("=== НАЧАЛО ИГРЫ ===")
for i, p in enumerate(game.players):
    print(f"  {i}: {p.name} — {len(p.hand)} карт, козыри: {sum(1 for c in p.hand if c.is_trump)}")
print(f"Козырь: {game.trump_suit}")
print(f"Первый атакующий: {game.players[game.attacker_idx].name}")
print()

for step in range(50):
    if game.phase.value != "playing":
        print(f"\nИгра окончена! Дурак: {game.fool.name if game.fool else 'Нет'}")
        break
    
    idx = game.current_player_idx
    p = game.players[idx]
    print(f"Step {step}: {p.name} (atk={idx==game.attacker_idx}, def={idx==game.defender_idx}), cards={len(p.hand)}, table={len(game.table)}")
    
    if p.is_human:
        # Форсим первую карту для атаки или защиты
        if idx == game.attacker_idx:
            if p.hand:
                ok, msg = game.attack(idx, 0)
                print(f"  → attack(0): {ok}, {msg}")
            else:
                print("  → Нет карт! Пасуем")
                game.pass_turn(idx)
        elif idx == game.defender_idx:
            if game.table and game.table[-1].defense is None:
                if p.hand:
                    ok, msg = game.defend(idx, 0)
                    print(f"  → defend(0): {ok}, {msg}")
                    if not ok and len(p.hand) > 1:
                        ok, msg = game.defend(idx, 1)
                        print(f"  → defend(1): {ok}, {msg}")
                    if not ok:
                        ok, msg = game.take_cards(idx)
                        print(f"  → take: {ok}, {msg}")
                else:
                    ok, msg = game.take_cards(idx)
                    print(f"  → take (no cards): {ok}, {msg}")
            else:
                print("  → Нечего отбивать, пасуем")
                game.pass_turn(idx)
        else:
            game.pass_turn(idx)
    else:
        result = game.bot_turn()
        print(f"  → bot: {result}")
        if not result:
            print("  → bot_turn вернул None, emergency pass")
            if idx != game.defender_idx:
                game.pass_turn(idx)
            else:
                if game.table and not game.table[-1].defense:
                    game.take_cards(idx)
                else:
                    game.pass_turn(idx)
    
    # Show table state
    if game.table:
        t = game.table[-1]
        print(f"  Table top: {t.attack} / {t.defense or '?'}")

print(f"\nФаза: {game.phase.value}, Раундов: {game.round_count}")
for i, p in enumerate(game.players):
    print(f"  {p.name}: {len(p.hand)} карт, fool={p.is_fool}")
