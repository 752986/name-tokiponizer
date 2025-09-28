from enum import Enum
import re
import sys

DEBUG = False
EXPLAIN = False

VOWELS = "aeiou"
CONSONANTS = "jklmnpstw"

# maps spelling to toki pona sounds
# sort order: vowels part of consonant digraphs, length, anchoring
# affects more letters first, more specific first
# example:
# - cie$ -> si
# - cie -> sije
# - ci -> si
# - ..(e)$ ->
# - c -> k
PHONEMES = [
	("qu", "k"),
	("phoe", "pi"),
	# ("ile$", "il"),
	("ene$", "in"),
	("ine$", "in"),
	("cea$", "sija"),
	("ceo$", "sijo"),
	("cia$", "sija"),
	("lde$", "lte"),
	("cie$", "si"),
	("gie$", "si"),
	("geo$", "so"),
	("^gia", "kija"),
	("^gie", "kije"),
	("^gio", "kijo"),
	("^giu", "kiju"),
	("gia", "sija"),
	("gie", "sije"),
	("gio", "sijo"),
	("giu", "siju"),
	("ile", "al"),
	("cea", "si"),
	("cee", "si"),
	("cei", "si"),
	("ceo", "sijo"),
	("ceu", "siju"),
	("cia", "sije"),
	("cie", "sije"),
	("cio", "sijo"),
	("ciu", "siju"),
	("chr", "kw"),
	("oah", "owa"),
	("^ea", "e"),
	("^gi", "ki"),
	("ai$", "a"),
	("ae$", "e"),
	("ea$", "ija"),
	("eo$", "ijo"),
	# ("ia$", "ija"),
	("ie$", "i"),
	("er$", "a"),
	("ey$", "i"),
	("cy$", "si"),
	("gh$", ""),
	("le$", "le"),
	# ("le$", "ol"),
	# ("(a).e[^ackx]$", "e"),
	("..(e)$", ""),
	("y$", "i"),
	("ch", "s"),
	("ce$", "s"),
	("ce", "se"),
	("ci", "si"),
	("cy", "saj"),
	("gg", "k"),
	("gi", "si"),
	("ge", "se"),
	("^ry", "waj"),
	("ry", "wi"),
	("sh", "s"),
	("th", "s"),
	("ae", "a"),
	# ("ai", "e"),
	("ai", "ej"),
	("ao", "aw"),
	("au", "a"),
	("ea", "i"),
	("ee", "i"),
	("ei", "i"),
	("eo", "ijo"),
	("eu", "ju"),
	("ia", "ija"),
	("ie", "ije"),
	("io", "ijo"),
	("iu", "iju"),
	("oa", "o"),
	("oe", "o"),
	("oi", "owi"),
	("oo", "u"),
	("ou", "u"),
	("ua", "uwa"),
	("ue", "uwe"),
	("ui", "uwi"),
	("uo", "wo"),
	("(y).e$", "aj"),
	# ("(i).e$", "i"),
	# ("(i).e$", "aj"),
	("b", "p"),
	("c", "k"),
	("d", "t"),
	("f", "p"),
	("g", "k"),
	("h", ""),
	("j", "s"),
	("q", "k"),
	("r", "w"),
	("v", "w"),
	("x", "s"),
	("y", "j"),
	("z", "s"),
]

# hypothetically valid but not really
BANNED = [
	("wu", "u"),
	("wo", "o"),
	("ji", "i"),
	("ti", "si"),
	("nn", "n"),
	("nm", "n"),
]

# options to break up consonant clusters
REDUCTION = [
	("wj", "wij"),
	("wl", "wal"),
	("j", "i"),
	# ("ts", "s"),
	# ("wl", "l"),
	# ("l", "o"),
	# ("w", "o"),
	# ("m", "n"),
]

# options to break up vowel clusters
GLIDES = [
	("ea", "eja"),
	("eo", "ejo"),
	("eu", "eju"),
	("ia", "ija"),
	("ie", "ije"),
	("io", "ijo"),
	("iu", "iju"),
	("oa", "owa"),
	("oe", "owe"),
	("oi", "owi"),
	("ua", "uwa"),
	("ue", "uwe"),
	("ui", "uwi"),
]

# which consonants to drop first from a cluster
DOMINANCE = [
	{
		"s",
		"n",
		"k",
	},
	{
		"t",
		"m",
		"p",
	},
	{
		"l",
	},
	{
		"j",
		"w",
	},
]

#TODO: swapping to break up neighboring consonant and vowel clusters
# when a vowel cluster is followed by a consonant that is either clustered or final,
# move it in between the last 2 vowels
# e.g. Gerald kealt -> kelat, Deutsch tois -> tosi

class Validity(Enum):
	VALID = 0
	BANNED_SYLLABLE = 1
	INVALID_PHONEME = 2
	WRONG_NASAL = 3
	VOWEL_CLUSTER = 4
	CONSONANT_CLUSTER = 5
	INVALID_END = 6

class Parser:

	def __init__(self, word: str):
		self.word: str = word.lower()
		self.pos: int = 0
		self.has_fix: bool = False

	def take(self) -> str:
		result =  self.word[self.pos]
		self.pos += 1
		if DEBUG: print("(" + result, "->", result + ")")
		return result

	def match(self, source: list[tuple[str, str]]) -> tuple[str, int]:
		for i, o in source:
			matches = re.finditer(i, self.word)
			for match in matches:
				groups = match.groups()
				if len(groups) > 0:
					if match.start(1) != self.pos:
						continue
					if DEBUG: print("[" + i + "]", self.word[self.pos:self.pos + len(groups[0])], "->", o)
					return o, len(groups[0])
				if match.start() != self.pos:
					continue
				if DEBUG: print(self.word[self.pos:self.pos + match.end() - match.start()], "->", o)
				return o, match.end() - match.start()

		return "", 0

	def deduplicate(self):
		self.pos = 0
		while self.pos + 1 < len(self.word):
			if self.word[self.pos] == self.word[self.pos + 1]:
				self.word = self.word[0:self.pos + 1] + self.word[self.pos + 2:]
			self.pos += 1

	def phonemize(self):
		if DEBUG: print("[phonemize]")

		result = ""
		self.pos = 0

		while self.pos < len(self.word):
			prev_pos = self.pos

			to_add, change = self.match(PHONEMES)
			# if DEBUG and change > 0: print(self.word[self.pos:self.pos + change], "->", to_add)
			result += to_add
			self.pos += change

			if prev_pos == self.pos:
				result += self.take()

		self.word = result

		self.deduplicate()

	def explain_validity(self, validity: Validity, pos: int) -> str:
		match validity:
			case Validity.VALID:
				return "Valid"
			case Validity.BANNED_SYLLABLE:
				return f"Found banned syllable {self.word[pos:pos + 2]} at {self.word[:pos]}_"
			case Validity.INVALID_PHONEME:
				return f"Found invalid phoneme {self.word[pos]} at {self.word[:pos]}_"
			case Validity.VOWEL_CLUSTER:
				return f"Found vowel cluster {self.word[pos:pos+self.get_cluster(VOWELS, pos)]} at {self.word[:pos]}_"
			case Validity.CONSONANT_CLUSTER:
				return f"Found consonant cluster {self.word[pos:pos+self.get_cluster(CONSONANTS, pos)]} at {self.word[:pos]}_"
			case Validity.WRONG_NASAL:
				return f"Found invalid 'm' that can become 'n' at {self.word[:pos]}_"
			case Validity.INVALID_END:
				return f"Invalid ending phoneme {self.word[-1]}"

	def validity(self) -> tuple[Validity, int]:
		class State(Enum):
			START = 0
			VOWEL = 1
			CONSONANT = 2
			N = 3
			M = 4

		for syllable, _ in BANNED:
			at = self.word.find(syllable)
			if at != -1:
				# if EXPLAIN: print(f"found banned syllable {syllable}")
				return Validity.BANNED_SYLLABLE, at

		state = State.START
		pos = 0

		while pos < len(self.word):
			ch = self.word[pos]
			if ch not in VOWELS and ch not in CONSONANTS:
				return Validity.INVALID_PHONEME, pos
			match state:
				case State.START:
					state = State.VOWEL if ch in VOWELS else State.CONSONANT
				case State.VOWEL:
					if ch == "n":
						state = State.N
					elif ch == "m":
						state = State.M
					elif ch in CONSONANTS:
						state = State.CONSONANT
					else:
						return Validity.VOWEL_CLUSTER, pos - 1
				case State.CONSONANT:
					if ch in VOWELS:
						state = State.VOWEL
					else:
						return Validity.CONSONANT_CLUSTER, pos - 1
				case State.N:
					state = State.VOWEL if ch in VOWELS else State.CONSONANT
				case State.M:
					if ch in CONSONANTS:
						return Validity.WRONG_NASAL, pos - 1
					else:
						state = State.VOWEL

			pos += 1

		if state == State.CONSONANT:
			# if EXPLAIN: print(f"{self.word}_: expected vowel")
			return Validity.INVALID_END, pos
		elif state == State.M:
			return Validity.WRONG_NASAL, pos - 1
		else:
			return Validity.VALID, 0

	def is_valid(self) -> bool:
		return self.validity()[0] == Validity.VALID

	def apply_fix(self, size: int, dictionary: list[tuple[str, str]]):
		start = self.pos
		end = self.pos + size
		result = ""

		while self.pos < end:
			prev_pos = self.pos

			to_add, change = self.match(dictionary)
			result += to_add
			self.pos += change

			if prev_pos == self.pos:
				result += self.take()

		if DEBUG: print(f"{self.word[start:end]} -> {result}")

		self.word = self.word[:start] + result + self.word[end:]

	def apply_cluster_fix(self, size: int, drop: str):
		cluster = self.word[self.pos:self.pos + size]
		if DEBUG: print(f"removing {drop} from cluster {cluster}:")
		for i, letter in enumerate(cluster[::-1]):
			if letter in drop:
				if DEBUG: print(f"{self.word} -> ", end="")
				letter_index = self.pos + (size - i - 1)
				self.word = self.word[:letter_index] + self.word[letter_index + 1:]
				self.pos += size
				if DEBUG: print(self.word)
				return

	def get_cluster(self, letters: str, pos: int | None = None) -> int:
		if pos == None:
			pos = self.pos

		length = 0
		while pos + length < len(self.word) and self.word[pos + length] in letters:
			length += 1

		if length >= 2:
			return length
		else:
			return 0

	def fix_single(self) -> bool:
		validity, at = self.validity()
		self.pos = at
		match validity:
			case Validity.VALID:
				return True
			case Validity.BANNED_SYLLABLE:
				self.apply_fix(2, BANNED)
			case Validity.INVALID_PHONEME:
				self.apply_fix(len(self.word) - self.pos, PHONEMES)
			case Validity.WRONG_NASAL:
				self.word = self.word[:self.pos] + "n" + self.word[self.pos + 1:]
			case Validity.VOWEL_CLUSTER:
				# first try glides
				result = self.word
				self.apply_fix(self.get_cluster(VOWELS), GLIDES)

				# if that did nothing, drop vowels
				if result == self.word:
					self.pos = at
					self.apply_cluster_fix(self.get_cluster(VOWELS), VOWELS)
			case Validity.CONSONANT_CLUSTER:
				# first try reductions
				result = self.word
				self.apply_fix(self.get_cluster(CONSONANTS), REDUCTION)

				# if that did nothing, apply dominance rules
				if result == self.word:
					self.pos = at
					for group in DOMINANCE[::-1]:
						prev_pos = self.pos
						self.apply_cluster_fix(self.get_cluster(CONSONANTS), "".join(group))
						if prev_pos != self.pos:
							break
			case Validity.INVALID_END:
				self.word = self.word[:-1]

		self.deduplicate()

		self.has_fix = True
		return False

	def fix(self):
		if DEBUG: print("[fix]")
		if EXPLAIN: print(f"Phonemized as {self.word}")

		while True:
			last = self.word

			if EXPLAIN:
				v, at = self.validity()
				print(self.explain_validity(v, at))

			result = self.fix_single()

			if EXPLAIN and not result:
				print(f"-> {self.word}")

			if self.word == last:
				return
			last = self.word

	def pretty_print_translaton(self, original: str) -> str:
		return f"{original} -> {self.word.capitalize()} {("✓" if self.has_fix else "🟊") if self.is_valid() else "✕"}"

def phonemize(word: str) -> str:
	p = Parser(word)
	p.phonemize()
	p.fix()
	return p.pretty_print_translaton(word)

def main():
	options: list[str] = []
	args_end = 1

	while True:
		if sys.argv[args_end] in [
			"--validate",
			"--explain",
			"--debug",
		]:
			options.append(sys.argv[args_end])
			args_end += 1
		else:
			break

	if "--explain" in options:
		global EXPLAIN
		EXPLAIN = True  # pyright: ignore[reportConstantRedefinition]

	if "--debug" in options:
		global DEBUG
		DEBUG = True  # pyright: ignore[reportConstantRedefinition]

	words = "".join(sys.argv[args_end:]).split(",")

	for i, word in enumerate(words):
		if i != 0:
			print()
		p = Parser(word)
		if "--validate" in options:
			v, at = p.validity()
			if v != Validity.VALID:
				print(p.explain_validity(v, at))
				_ = p.fix_single()
				print(p.pretty_print_translaton(word))
			else:
				print("Valid")
				print(f"{p.word.capitalize()} 🟊")
		else:
			p.phonemize()
			p.fix()
			print(p.pretty_print_translaton(word))

if __name__ == "__main__":
	main()
