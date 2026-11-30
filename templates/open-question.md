---
type: Open Question
title: {{question_in_a_few_words}}
description: {{one_sentence_description}}
tags: [question, {{tags}}]
status: draft
owner: human:{{owner}}
question_status: open             # open | answered | dropped | carried
asked_in: /fragments/{{fragment_file}}   # remove if it arose outside a fragment, and cite its origin in sources
# blocks: [/base/...]             # concepts this question holds up
# review_on: {{YYYY-MM-DD}}       # when to look at it again
# answered_by: /base/...          # the concept that answers it, set with question_status: answered
# carried_to: ../../base/questions/{{slug}}.md   # the parent's item it was carried up into, set with question_status: carried
generated: { by: {{actor}}, at: {{now}} }
sources: []
---

{{How to write this concept: OKF-WRITING-GUIDE.md, in the okf-standard skill's references. Delete this line.}}

# Question

{{The question, in one or two sentences. Not a guess at the answer: what the team knows goes in What is known.}}

# Why it matters

{{What the question holds up and what goes wrong while it is unanswered, in one paragraph. A link to each blocked concept.}}

# What is known

{{What the team knows so far, one line per fact, each with its source. Not the discussion that brought it out: that is in the source fragment.}}

# Answer

{{Left out, with its heading, while the question is open or carried. Once it is answered, a summary of the answer in one or two sentences and a link to the concept that holds it. Once it is dropped, the reason in one sentence.}}
