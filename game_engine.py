import random
import time
from typing import List, Optional, Dict, Any, Set, Tuple
from dataclasses import dataclass, field
from enum import Enum

SUITS = ['♠', '♥', '♣', '♦']
RANKS = ['6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
RANK_VALUE = {r: i for i, r in enumerate(RANKS)}

class GameMode(Enum):
    PODKIDNOY = "podkidnoy"      # Подкидной (можно подкидывать)
    PEREVODNOY = "perevodnoy"    # Переводной (можно переводить)

class GamePhase(Enum):
    WAITING = "waiting"
    PLAYING = "playing"
    ROUND_END = "round_end"
    ENDED = "ended"

@dataclass
class Card:
    suit: str
    rank: str
    is_trump: bool = False
    
    @property
    def value(self) -> int:
        return RANK_VALUE[self.rank]
    
    def to_dict(self) -> dict:
        return {"suit": self.suit, "rank": self.rank, "is_trump": self.is_trump}
    
    def __repr__(self):
        return f"{self.rank}{self.suit}"
    
    def __eq__(self, other):
        return isinstance(other, Card) and self.suit == other.suit and self.rank == other.rank
    
    def __hash__(self):
        return hash((self.suit, self.rank))

@dataclass
class Player:
    user_id: int
    name: str
    hand: List[Card] = field(default_factory=list)
    is_human: bool = True
    is_fool: bool = False
    avatar: str = "🤠"
    score: int = 0          # Очки за текущую сессию
    games_played: int = 0
    games_won: int = 0
    rating: int = 1000      # Рейтинг (как в шахматах)
    
    def card_count(self) -> int:
        return len(self.hand)
    
    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "name": self.name,
            "card_count": self.card_count(),
            "is_human": self.is_human,
            "is_fool": self.is_fool,
            "avatar": self.avatar,
            "score": self.score,
            "rating": self.rating
        }

@dataclass
class TablePair:
    attack: Card
    defense: Optional[Card] = None
    attacker_idx: int = 0
    
    def to_dict(self) -> dict:
        return {
            "attack": self.attack.to_dict(),
            "defense": self.defense.to_dict() if self.defense else None,
            "attacker_idx": self.attacker_idx
        }

@dataclass
class MoveLog:
    player_idx: int
    action: str  # attack, defend, take, pass, bito, transfer
    card: Optional[Card] = None
    timestamp: float = field(default_factory=time.time)
    
    def to_dict(self) -> dict:
        return {
            "player_idx": self.player_idx,
            "action": self.action,
            "card": self.card.to_dict() if self.card else None,
            "timestamp": self.timestamp
        }

class SmartAI:
    """Умный ИИ с памятью и стратегией"""
    
    def __init__(self, player_idx: int):
        self.player_idx = player_idx
        self.seen_cards: Set[Card] = set()        # Карты, которые видел
        self.known_hands: Dict[int, Set[str]] = {}  # Известные карты соперников
        self.played_ranks: Set[str] = set()        # Какие достоинства уже были
        self.aggressive = random.choice([0.3, 0.5, 0.7])  # Стиль игры
        
    def see_card(self, card: Card):
        self.seen_cards.add(card)
        self.played_ranks.add(card.rank)
        
    def estimate_trumps_left(self, total_deck: int, deck_left: int) -> float:
        """Оценка вероятности, что у соперника козыри"""
        trump_seen = sum(1 for c in self.seen_cards if c.is_trump)
        total_trumps = 9  # 9 козырей в колоде
        trumps_left = total_trumps - trump_seen
        if deck_left <= 0:
            return 0.5
        return min(0.9, trumps_left / (deck_left + 6))  # +6 примерно карты в руке
    
    def can_defend_probability(self, attack: Card, opponent_idx: int, 
                               known_cards: List[Card]) -> float:
        """Вероятность, что соперник сможет отбиться"""
        # Если мы видели много его карт, оцениваем точнее
        if opponent_idx in self.known_hands:
            known = self.known_hands[opponent_idx]
            has_defense = any(
                (c.is_trump and not attack.is_trump) or
                (c.suit == attack.suit and RANK_VALUE[c.rank] > RANK_VALUE[attack.rank])
                for c in known
            )
            if has_defense:
                return 0.8
            else:
                return 0.1
        return 0.5  # Не знаем
    
    def choose_attack_card(self, hand: List[Card], table: List[TablePair], 
                          game_mode: GameMode) -> Tuple[int, Card]:
        """Выбор карты для атаки. Возвращает (index, card)"""
        valid_cards = []
        
        if not table:
            # Первая атака - выбираем младшую не-козырную карту
            non_trumps = [(i, c) for i, c in enumerate(hand) if not c.is_trump]
            if non_trumps:
                valid_cards = non_trumps
            else:
                valid_cards = list(enumerate(hand))
        else:
            # Подкидывание
            ranks_on_table = set()
            for pair in table:
                ranks_on_table.add(pair.attack.rank)
                if pair.defense:
                    ranks_on_table.add(pair.defense.rank)
            
            for i, card in enumerate(hand):
                if card.rank in ranks_on_table:
                    valid_cards.append((i, card))
        
        if not valid_cards:
            return -1, None
        
        # Стратегия: чаще атакуем младшими картами, но иногда старшими если агрессивный
        valid_cards.sort(key=lambda x: (x[1].is_trump, x[1].value))
        
        if random.random() < self.aggressive and len(valid_cards) > 1:
            # Агрессивный ход - берём не самую младшую
            idx = min(len(valid_cards) - 1, random.randint(1, len(valid_cards) - 1))
            return valid_cards[idx]
        
        return valid_cards[0]  # Младшая карта
    
    def choose_defense_card(self, hand: List[Card], attack: Card) -> Tuple[int, Card]:
        """Выбор карты для защиты"""
        valid_cards = []
        for i, card in enumerate(hand):
            if (card.is_trump and not attack.is_trump) or \
               (card.suit == attack.suit and card.value > attack.value):
                valid_cards.append((i, card))
        
        if not valid_cards:
            return -1, None
        
        # Сортируем по стоимости (чтобы тратить минимум)
        valid_cards.sort(key=lambda x: (x[1].is_trump, x[1].value))
        
        # Если у нас мало карт и много козырей - тратим козырь только если нужно
        trump_count = sum(1 for c in hand if c.is_trump)
        non_trump_defenses = [c for c in valid_cards if not c[1].is_trump]
        
        if non_trump_defenses and trump_count <= 2:
            return non_trump_defenses[0]
        
        return valid_cards[0]
    
    def should_transfer(self, hand: List[Card], table: List[TablePair]) -> bool:
        """Решение о переводе (для переводного режима)"""
        if not table or not table[-1].defense:
            return False
        
        # Переводим если у нас много карт этого достоинства
        last_rank = table[-1].attack.rank
        same_rank_count = sum(1 for c in hand if c.rank == last_rank)
        
        return same_rank_count >= 2 and random.random() < 0.7

class DurakGame:
    def __init__(self, game_id: str, game_mode: GameMode = GameMode.PODKIDNOY):
        self.game_id = game_id
        self.game_mode = game_mode
        self.phase: GamePhase = GamePhase.WAITING
        
        # Cards
        self.deck: List[Card] = []
        self.trump_suit: str = ""
        self.trump_card: Optional[Card] = None
        
        # Players
        self.players: List[Player] = []
        self.ai_brains: Dict[int, SmartAI] = {}  # idx -> brain
        
        # Game state
        self.table: List[TablePair] = []
        self.attacker_idx: int = 0
        self.defender_idx: int = 0
        self.current_player_idx: int = 0
        self.passed_players: Set[int] = set()
        self.discard_pile: List[Card] = []
        
        # History
        self.move_log: List[MoveLog] = []
        self.round_count: int = 0
        
        # Timer
        self.turn_start_time: float = 0
        self.turn_timeout: int = 30  # seconds
        
        # Results
        self.winner: Optional[Player] = None
        self.fool: Optional[Player] = None
        self.round_results: List[Dict] = []
        
    def add_player(self, user_id: int, name: str, avatar: str = "🤠") -> bool:
        if len(self.players) >= 4:
            return False
        if any(p.user_id == user_id for p in self.players):
            return False
        idx = len(self.players)
        self.players.append(Player(user_id=user_id, name=name, avatar=avatar))
        return True
    
    def add_bot(self, name: str, avatar: str = "🤖", skill_level: float = 0.5) -> None:
        bot_id = -(len(self.players) + 1)
        idx = len(self.players)
        self.players.append(Player(user_id=bot_id, name=name, is_human=False, avatar=avatar))
        brain = SmartAI(idx)
        brain.aggressive = skill_level
        self.ai_brains[idx] = brain
    
    def start_game(self) -> bool:
        if len(self.players) < 2:
            return False
        self._create_deck()
        self._deal_cards()
        self._find_first_attacker()
        self.phase = GamePhase.PLAYING
        self.round_count = 1
        self.passed_players.clear()
        self.table.clear()
        self.move_log.clear()
        self.turn_start_time = time.time()
        return True
    
    def _create_deck(self):
        self.deck = [Card(s, r) for s in SUITS for r in RANKS]
        random.shuffle(self.deck)
        self.trump_card = self.deck[-1]
        self.trump_suit = self.trump_card.suit
        self.trump_card.is_trump = True
        for card in self.deck:
            if card.suit == self.trump_suit:
                card.is_trump = True
    
    def _deal_cards(self):
        for _ in range(6):
            for player in self.players:
                if self.deck:
                    card = self.deck.pop()
                    card.is_trump = (card.suit == self.trump_suit)
                    player.hand.append(card)
        for p in self.players:
            p.hand.sort(key=lambda c: (not c.is_trump, SUITS.index(c.suit), c.value))
    
    def _find_first_attacker(self):
        min_trump = None
        min_idx = 0
        for i, player in enumerate(self.players):
            for card in player.hand:
                if card.is_trump:
                    if min_trump is None or card.value < min_trump.value:
                        min_trump = card
                        min_idx = i
        self.attacker_idx = min_idx
        self.defender_idx = self.get_next_player(self.attacker_idx)
        self.current_player_idx = self.attacker_idx
    
    def get_next_player(self, idx: int) -> int:
        nxt = (idx + 1) % len(self.players)
        loop_guard = 0
        while nxt != idx and (self.players[nxt].is_fool or not self._player_is_active(nxt)):
            nxt = (nxt + 1) % len(self.players)
            loop_guard += 1
            if loop_guard > len(self.players):
                return idx
        return nxt
    
    def get_prev_player(self, idx: int) -> int:
        prv = (idx - 1 + len(self.players)) % len(self.players)
        while prv != idx and self.players[prv].is_fool:
            prv = (prv - 1 + len(self.players)) % len(self.players)
        return prv
    
    def can_attack(self, card: Card) -> bool:
        if not self.table:
            return True
        if len(self.table) >= 6:
            return False
        # Проверка: у защищающегося должно быть достаточно карт
        defender_hand_size = self.players[self.defender_idx].card_count()
        if len(self.table) >= defender_hand_size:
            return False
        ranks = set()
        for pair in self.table:
            ranks.add(pair.attack.rank)
            if pair.defense:
                ranks.add(pair.defense.rank)
        return card.rank in ranks
    
    def can_defend(self, attack: Card, defense: Card) -> bool:
        if defense.is_trump and not attack.is_trump:
            return True
        if defense.suit == attack.suit and defense.value > attack.value:
            return True
        return False
    
    def attack(self, player_idx: int, card_idx: int) -> tuple[bool, str]:
        if self.phase != GamePhase.PLAYING:
            return False, "Игра не начата"
        if self.current_player_idx != player_idx:
            return False, "Не ваш ход"
        
        player = self.players[player_idx]
        is_attacker = (player_idx == self.attacker_idx)
        is_helper = (player_idx != self.attacker_idx and player_idx != self.defender_idx 
                     and self.table and len(self.table) < 6)
        
        if not (is_attacker or is_helper):
            return False, "Сейчас не ваша очередь атаковать"
        
        if card_idx < 0 or card_idx >= len(player.hand):
            return False, "Неверная карта"
        
        card = player.hand[card_idx]
        if not self.can_attack(card):
            return False, "Эту карту нельзя подкинуть"
        
        self.table.append(TablePair(attack=card, attacker_idx=player_idx))
        player.hand.pop(card_idx)
        self.current_player_idx = self.defender_idx
        self.passed_players.discard(player_idx)
        self.turn_start_time = time.time()
        
        self.move_log.append(MoveLog(player_idx, "attack", card))
        
        # Обновляем память AI
        for brain in self.ai_brains.values():
            brain.see_card(card)
        
        self._mark_finished_players()
        self._check_game_over()
        return True, "OK"
    
    def defend(self, player_idx: int, card_idx: int) -> tuple[bool, str]:
        if self.phase != GamePhase.PLAYING:
            return False, "Игра не начата"
        if player_idx != self.defender_idx:
            return False, "Вы не защищаетесь"
        if self.current_player_idx != player_idx:
            return False, "Не ваш ход"
        if not self.table or self.table[-1].defense is not None:
            return False, "Нечего отбивать"
        
        player = self.players[player_idx]
        if card_idx < 0 or card_idx >= len(player.hand):
            return False, "Неверная карта"
        
        card = player.hand[card_idx]
        attack = self.table[-1].attack
        
        if not self.can_defend(attack, card):
            return False, "Эта карта не бьет атакующую"
        
        self.table[-1].defense = card
        player.hand.pop(card_idx)
        self.current_player_idx = self.attacker_idx
        # НЕ очищаем passed_players — attacker который уже пасовал не должен атаковать снова
        self.turn_start_time = time.time()
        
        self.move_log.append(MoveLog(player_idx, "defend", card))
        
        for brain in self.ai_brains.values():
            brain.see_card(card)
        
        self._mark_finished_players()
        self._check_game_over()
        return True, "OK"
    
    def transfer(self, player_idx: int, card_idx: int) -> tuple[bool, str]:
        """Перевод атаки (только для переводного режима)"""
        if self.game_mode != GameMode.PEREVODNOY:
            return False, "Перевод запрещен в этом режиме"
        if self.phase != GamePhase.PLAYING:
            return False, "Игра не начата"
        if player_idx != self.defender_idx:
            return False, "Вы не защищаетесь"
        
        player = self.players[player_idx]
        if card_idx < 0 or card_idx >= len(player.hand):
            return False, "Неверная карта"
        
        card = player.hand[card_idx]
        
        # Проверяем: карта того же достоинства, что и последняя атака
        if not self.table:
            return False, "Нечего переводить"
        
        last_attack = self.table[-1].attack
        if card.rank != last_attack.rank:
            return False, "Можно переводить только картой того же достоинства"
        
        # Переводим атаку следующему игроку
        player.hand.pop(card_idx)
        self.table.append(TablePair(attack=card, attacker_idx=player_idx))
        
        # Новый защищающийся
        self.defender_idx = self.get_next_player(self.defender_idx)
        self.current_player_idx = self.defender_idx
        self.attacker_idx = player_idx  # Тот кто перевёл, теперь атакующий
        self.passed_players.clear()
        self.turn_start_time = time.time()
        
        self.move_log.append(MoveLog(player_idx, "transfer", card))
        return True, "Перевод!"
    
    def take_cards(self, player_idx: int) -> tuple[bool, str]:
        if self.phase != GamePhase.PLAYING:
            return False, "Игра не начата"
        if player_idx != self.defender_idx:
            return False, "Вы не защищаетесь"
        
        player = self.players[player_idx]
        for pair in self.table:
            player.hand.append(pair.attack)
            if pair.defense:
                player.hand.append(pair.defense)
        
        self.table = []
        self._draw_cards()
        
        if self._check_game_over():
            return True, "Игра окончена"
        
        # После взятия: тот кто взял, следующий атакует
        self.attacker_idx = self.get_next_player(player_idx)
        self.defender_idx = self.get_next_player(self.attacker_idx)
        self.current_player_idx = self.attacker_idx
        self.passed_players.clear()
        
        for p in self.players:
            p.hand.sort(key=lambda c: (not c.is_trump, SUITS.index(c.suit), c.value))
        
        self.move_log.append(MoveLog(player_idx, "take", None))
        self.turn_start_time = time.time()
        
        return True, "Вы взяли карты"
    
    def bito(self, player_idx: int) -> tuple[bool, str]:
        if self.phase != GamePhase.PLAYING:
            return False, "Игра не начата"
        
        # Проверяем что текущий игрок может сказать бито
        is_attacker = (player_idx == self.attacker_idx)
        is_helper = (player_idx != self.attacker_idx and player_idx != self.defender_idx)
        
        if not (is_attacker or is_helper) and player_idx != self.defender_idx:
            return False, "Нельзя сказать бито"
        
        if not self.table or any(p.defense is None for p in self.table):
            return False, "Есть неотбитые карты"
        
        # Переносим карты в отбой
        for pair in self.table:
            self.discard_pile.append(pair.attack)
            if pair.defense:
                self.discard_pile.append(pair.defense)
        
        self.table = []
        self._draw_cards()
        
        if self._check_game_over():
            return True, "Игра окончена"
        
        # Защитившийся атакует следующего
        self.attacker_idx = self.defender_idx
        self.defender_idx = self.get_next_player(self.attacker_idx)
        self.current_player_idx = self.attacker_idx
        self.passed_players.clear()
        
        for p in self.players:
            p.hand.sort(key=lambda c: (not c.is_trump, SUITS.index(c.suit), c.value))
        
        self.move_log.append(MoveLog(player_idx, "bito", None))
        self.turn_start_time = time.time()
        self.round_count += 1
        
        return True, "Бито!"
    
    def pass_turn(self, player_idx: int) -> tuple[bool, str]:
        if self.phase != GamePhase.PLAYING:
            return False, "Игра не начата"
        
        is_helper = (player_idx != self.attacker_idx and player_idx != self.defender_idx)
        if not (is_helper or player_idx == self.attacker_idx):
            return False, "Нельзя пасовать"
        
        self.passed_players.add(player_idx)
        
        # Автоматически добавляем "вышедших" игроков в passed
        for i in range(len(self.players)):
            if not self._player_is_active(i) and i not in self.passed_players:
                self.passed_players.add(i)
        
        # Если стол пустой и атакующий пасует — переходим к следующему раунду
        if player_idx == self.attacker_idx and not self.table:
            # Атакующий не хочет/не может атаковать — следующий игрок атакует
            if self._check_game_over():
                return True, "Игра окончена"
            
            self.attacker_idx = self.get_next_player(self.attacker_idx)
            self.defender_idx = self.get_next_player(self.attacker_idx)
            self.current_player_idx = self.attacker_idx
            self.passed_players.clear()
            self.turn_start_time = time.time()
            self.round_count += 1
            self.move_log.append(MoveLog(player_idx, "pass", None))
            return True, "Следующий раунд"
        
        all_passed = all(
            i in self.passed_players or i == self.defender_idx or self.players[i].is_fool or not self._player_is_active(i)
            for i in range(len(self.players))
        )
        
        if all_passed:
            # Переносим карты в отбой
            for pair in self.table:
                self.discard_pile.append(pair.attack)
                if pair.defense:
                    self.discard_pile.append(pair.defense)
            
            self.table = []
            self._draw_cards()
            
            if self._check_game_over():
                return True, "Игра окончена"
            
            self.attacker_idx = self.defender_idx
            self.defender_idx = self.get_next_player(self.attacker_idx)
            self.current_player_idx = self.attacker_idx
            self.passed_players.clear()
            
            for p in self.players:
                p.hand.sort(key=lambda c: (not c.is_trump, SUITS.index(c.suit), c.value))
            
            self.move_log.append(MoveLog(player_idx, "pass", None))
            self.turn_start_time = time.time()
            self.round_count += 1
            
            return True, "Все спасовали, следующий раунд"
        
        self.current_player_idx = self.get_next_player(self.current_player_idx)
        while self.current_player_idx in self.passed_players or self.players[self.current_player_idx].is_fool:
            self.current_player_idx = self.get_next_player(self.current_player_idx)
        
        self.move_log.append(MoveLog(player_idx, "pass", None))
        self.turn_start_time = time.time()
        
        return True, "Пас"
    
    def _draw_cards(self):
        idx = self.attacker_idx
        for _ in range(len(self.players)):
            player = self.players[idx]
            while player.card_count() < 6 and self.deck:
                card = self.deck.pop()
                card.is_trump = (card.suit == self.trump_suit)
                player.hand.append(card)
            idx = self.get_next_player(idx)
    
    def _check_game_over(self) -> bool:
        """Проверка окончания игры. Дурак — тот, кто остался с картами."""
        # Если все кроме одного вышли — оставшийся дурак
        active = [p for p in self.players if not p.is_fool]
        if len(active) == 1:
            active[0].is_fool = True
            self.fool = active[0]
            self.phase = GamePhase.ENDED
            self._update_scores()
            return True
        
        # Если колода пустая — смотрим кто остался с картами
        if not self.deck:
            with_cards = [p for p in self.players if p.hand and not p.is_fool]
            if len(with_cards) == 1:
                # Один остался с картами = дурак
                with_cards[0].is_fool = True
                self.fool = with_cards[0]
                self.phase = GamePhase.ENDED
                self._update_scores()
                return True
            if len(with_cards) == 0:
                # Все разыграли карты — ничья
                self.phase = GamePhase.ENDED
                self._update_scores()
                return True
        
        return False
    
    def _mark_finished_players(self):
        """Помечает игроков без карт как вышедших."""
        if not self.deck:
            for p in self.players:
                if not p.hand and not p.is_fool:
                    # Игрок вышел — он НЕ дурак, просто не участвует
                    pass
        # Также проверяем: если у игрока нет карт и он не может взять — вышел
        for p in self.players:
            if not p.hand and not self.deck and not p.is_fool:
                pass
    
    def _player_is_active(self, idx: int) -> bool:
        """Проверяет, активен ли игрок (не дурак и есть карты или колода не пуста)"""
        p = self.players[idx]
        if p.is_fool:
            return False
        if not p.hand and not self.deck:
            return False
        return True
    
    def _update_scores(self):
        """Обновление очков после раунда"""
        if not self.fool:
            return
        
        # Дурак получает 0 очков, остальные +1
        for p in self.players:
            if p == self.fool:
                p.games_played += 1
            else:
                p.score += 1
                p.games_played += 1
                p.games_won += 1
                p.rating += 25
        self.fool.rating = max(0, self.fool.rating - 10)
        
        self.round_results.append({
            "round": self.round_count,
            "fool": self.fool.name,
            "scores": [(p.name, p.score) for p in self.players]
        })
    
    def get_game_state(self, for_player: int = None) -> dict:
        state = {
            "game_id": self.game_id,
            "game_mode": self.game_mode.value,
            "phase": self.phase.value,
            "trump_suit": self.trump_suit,
            "trump_card": self.trump_card.to_dict() if self.trump_card else None,
            "deck_count": len(self.deck),
            "players": [p.to_dict() for p in self.players],
            "table": [t.to_dict() for t in self.table],
            "attacker_idx": self.attacker_idx,
            "defender_idx": self.defender_idx,
            "current_player_idx": self.current_player_idx,
            "your_idx": for_player,
            "round_count": self.round_count,
            "turn_time_left": max(0, self.turn_timeout - int(time.time() - self.turn_start_time)),
            "move_log": [m.to_dict() for m in self.move_log[-10:]],
            "winner": self.winner.to_dict() if self.winner else None,
            "fool": self.fool.to_dict() if self.fool else None,
            "can_transfer": self.game_mode == GameMode.PEREVODNOY and self.table and self.table[-1].defense is None
        }
        
        if for_player is not None and 0 <= for_player < len(self.players):
            state["your_cards"] = [c.to_dict() for c in self.players[for_player].hand]
        else:
            state["your_cards"] = []
        
        return state
    
    def bot_turn(self) -> Optional[dict]:
        if self.phase != GamePhase.PLAYING:
            return None
        player = self.players[self.current_player_idx]
        if player.is_human:
            return None
        
        brain = self.ai_brains.get(self.current_player_idx)
        if not brain:
            return None
        
        is_attacker = (self.current_player_idx == self.attacker_idx)
        is_defender = (self.current_player_idx == self.defender_idx)
        is_helper = (not is_attacker and not is_defender and self.table and len(self.table) < 6)
        
        if is_attacker or is_helper:
            idx, card = brain.choose_attack_card(player.hand, self.table, self.game_mode)
            if idx >= 0:
                success, msg = self.attack(self.current_player_idx, idx)
                if not success:
                    # Атака не удалась — пасуем
                    success, msg = self.pass_turn(self.current_player_idx)
                    return {"action": "pass", "success": success, "msg": msg}
                return {"action": "attack", "success": success, "msg": msg, "card": card.to_dict() if card else None}
            else:
                success, msg = self.pass_turn(self.current_player_idx)
                return {"action": "pass", "success": success, "msg": msg}
        
        elif is_defender:
            # Проверяем возможность перевода
            if self.game_mode == GameMode.PEREVODNOY and self.table and self.table[-1].defense is None:
                if brain.should_transfer(player.hand, self.table):
                    # Ищем карту для перевода
                    last_rank = self.table[-1].attack.rank
                    for i, c in enumerate(player.hand):
                        if c.rank == last_rank:
                            success, msg = self.transfer(self.current_player_idx, i)
                            return {"action": "transfer", "success": success, "msg": msg}
            
            if self.table and self.table[-1].defense is None:
                attack = self.table[-1].attack
                idx, card = brain.choose_defense_card(player.hand, attack)
                if idx >= 0:
                    success, msg = self.defend(self.current_player_idx, idx)
                    return {"action": "defend", "success": success, "msg": msg}
                else:
                    success, msg = self.take_cards(self.current_player_idx)
                    return {"action": "take", "success": success, "msg": msg}
            elif self.table and all(p.defense for p in self.table):
                # Всё отбито — говорим бито
                success, msg = self.bito(self.current_player_idx)
                return {"action": "bito", "success": success, "msg": msg}
            else:
                success, msg = self.take_cards(self.current_player_idx)
                return {"action": "take", "success": success, "msg": msg}
        
        return None
