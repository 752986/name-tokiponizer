# About
A simple rules-based script to tokiponize english names. Since this is optimized for names, it probably will give weird results for other kinds of words. Actually, it will also give weird results for names, since there are so many ways of spelling things in english.

I made this for fun, so don't treat it as an objective source of truth. If you're trying to decide what your name should be in toki pona, I don't recommend using this tool for that.

# Usage
Make sure you have a recent-ish version of python on your computer. There are no dependencies besides the python standard library.

Clone this repository, and run `python main.py input-name`. You can use the `--explain` option to see what problems the tool finds amd fixes, and you can use the `--debug` option to see every step it takes. Make sure to put any options *before* the name you input.

The result will have `✓` beside it if the tool had to drop or rearrange some sounds to fit the rules, otherwise it will have `🟊` if it was able to make a 1:1 match. In `--validate` mode, it might have `✕` instead if the result still doesn't follow the rules.

The `--validate` option skips the english -> toki pona phonemization step, so you can check that a toki pona name you came up with follows toki pona's phonotactic rules. Keep in mind that it will only tell you about 1 problem at a time, so you might need multiple passes to get a result that follows the rules.

By default the tool ignores spaces between words. This is intentional, since a common strategy is to blend someone's first and last name together. If you want it to regard each name as separate, use commas.

This uses a pretty simple phonemization system, and doesn't have any hardcoded names, so it will definitely get some things wrong. If its output doesn't seem right, you might try using a more phonetic spelling of the name (e.g. `Beatrice` -> `Beeatrice`). However, you can almost certainly just come up with a better tokiponization yourself! One other obvious weakness of this tool is that it doesn't know how to *add* vowels to preserve an important consonant.

# How it works
## Phonemization
This step uses regex-based rules to turn input into toki pona phonemes / spelling. Usually it ends up as a mess of consonant and vowel clusters.

## Validation
This step uses a state machine to parse the phonemes and find problems where the word doesn't follow the phonotactic rules. When it finds a problem, the fixing step is invoked, before returning here to look for more problems.

States:
- start
- vowel
- `n`
- `m`
- consonant

Possible results (sent to fixing step):
- valid
- banned syllable
- invalid phoneme (i.e. not in the toki pona alphabet)
- vowel cluster
- consonant cluster
- `m` that should become `n`
- invalid ending phoneme

## Fixing
Based on the problem reported from the validation step, this step tries relevant things from this list in order, until it makes at least some amount of progress. Then the validation step is run again to see what the next problem is.
- replaced "banned" clusters, e.g. `wo` -> `o`, `nm` -> `n`, etc.
- replace non-phonemes with their counterpart from the phoneme table (only used in `--validate` mode)
- replace an invalid `m` with an `n` where appropriate
- split up vowel clusters with glides, e.g. `io` -> `ijo`
- drop vowels from the end of a vowel cluster
- split up consonant clusters, e.g. `wl` -> `wal`, `j` -> `i`
- drop consonants from a consonant cluster, following a priority order
- drop trailing consonants

# Future work
- separate out the phoneme data, to support other languages
- track letters through the process, to preserve spaces and capitalization
- ability to detect multiple problems at once before fixing them
- web version
