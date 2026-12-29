# Move learning and battle Bag

Apply `growing.patch` to `10c87b3` from the repository root.

- Battle experience and Rare Candy queue level-up moves in order. An open slot learns the move automatically. With four moves, select one to replace or skip the offer. HM slots are protected, and a replacement starts with full PP.
- BAG opens the existing pocket and party screens. Successful medicine, berry, and single-stat X item use spends one item and takes the player's turn. Canceling or selecting an ineffective or unsupported item spends nothing. The four existing balls still work in wild battles. Attempting to throw one in a trainer battle uses the existing refusal message.
- The new prompts use original wording. Evolution and expanded ROM artwork extraction are outside this patch. Save format and validation are untouched.

Verified with `git diff --check` using `cr-at-eol`, then `git apply --check` and a trial apply on a fresh `git archive 10c87b3` copy. The applied files matched the edited files byte for byte, with their original line endings.

Added cases to `FDex::Check` for lesson queuing, HM protection, replacement PP, item use and turn costs, X item caps, and trainer ball refusal. Unreal compilation, those checks, and in-game behavior are unverified.
