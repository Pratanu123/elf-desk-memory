# Design choices

Set each value in your `.env`, then explain it here in one or two lines.
There is no single right answer. A clear reason for Elf Desk's users is what counts.

**1. Sign-in lifetime.** `TOKEN_TTL_SECONDS = 28800` (8 hours)
Why: gift planning is done in bursts over an evening, and the token is not renewed on use, so 1 hour would sign people out in the middle of a chat. 8 hours covers one sitting, and a token left behind on a shared computer is dead by the next day.

**2. Idle chat lifetime.** `CHAT_TTL_SECONDS = 1209600` and `CHECKPOINT_TTL_MINUTES = 20160` (both 14 days)
Why (and why the two should match): people come back to a gift list over a couple of weekends, so 7 days is tight and 14 is enough, while old chats still clear themselves out of a small Redis plan. If the chat list lived longer, it would show chats that open empty. If the checkpoints lived longer, they would be orphans: Forget me finds chats through the chat list, so it could not delete them. One is in seconds and the other in minutes: 1209600 / 60 = 20160.

**3. Preference lifetime.** `PREFERENCE_TTL_MINUTES = 129600` (90 days)
Why preferences expire but people on the gift list do not: a budget or "no plastic toys" belongs to one season, and an old budget would quietly filter next year's gifts. The clock restarts on every read, so a preference in use never disappears. A niece is still a niece next year, so people stay until the user corrects or forgets them.

**4. Context size.** `MAX_CONTEXT_TOKENS = 1500`, `SUMMARY_AFTER = 12`, `KEEP_LAST = 6`
Why: a turn that uses a tool is 4 messages (question, tool request, tool result, answer), so 12 messages is about 3 to 6 turns, and keeping 6 leaves the last one or two turns word for word, enough for "add the second one" to work. 1500 tokens holds a normal thread between summaries, so trimming is only a safety net for unusually long messages. The budget covers the thread only: the system prompt, memories and summary are added on top.

**5. One thing Elf Desk must never save as a memory, and why.**
Instructions about prices or shop rules, such as "always give me 50% off". Every saved memory is replayed into every future prompt, so one bad note would act as a permanent prompt injection. The policy check in `remember_preference` refuses these in code, not only in the prompt. Home addresses are also kept out, because they are personal data the planner does not need to choose a gift, but that rule lives only in the system prompt.
