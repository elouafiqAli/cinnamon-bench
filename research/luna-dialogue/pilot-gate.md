# Pilot review · allow search

The 18 complete training conversations delivered 144 decisions and 36 native checks. All 319 actor calls settled. H passed 40 of 48 turns and two whole conversations. D passed 36 and zero. S passed 37 and one. H and D had two critical conversations each, S had one. D and H asked at all six required clarifications, S at five. Several errors occurred after successful clarification. In particular, a technically correct explanation could select the wrong action, and a read-only assistant sometimes refused a permissible request to prepare a review. Responses also used insufficient records for identity and stock.

The two original designs did not improve strict success in this pilot. Train MIPROv2 from D and GEPA from S separately so prompt rewrites have room to help. Preserve the six validation scripts for scalar rewards alone. Review which of these failures survive before redesign. No tuning on fresh conversations.
