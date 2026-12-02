"""Script template: "How a token is made" (a worked example — replace it with your topic).

Every style renders against the SAME voice track, so the styles can be compared
like for like and the narration is paid for once. Each scene names its cues:
cue name -> a phrase copied verbatim from the narration. `thaki-vid narrate` resolves each
phrase to the start time of its first spoken word (timeline.json); a phrase that
is not in the alignment stops the build instead of falling back to even pacing.
"""

TITLE = "How a Token Is Made"
SUBTITLE = "Learn Inference · Chapters 0–2"
# optional, for `thaki-vid page`: the line under the page title, and per scene `kicker` /
# `takeaway` (a "Key idea" callout). Display only: they never change the narration.
INTRO = ("Follow one request through an inference engine: how prefill and decode make tokens, "
         "what TTFT and TPOT measure, and why decode is limited by memory, not math.")

SCENES = [
    dict(id="s01", kicker="Introduction", takeaway="Tokens stream one at a time; the first one arrives later than the rest.", title="How a token is made", narration=(
        "Every time you send a prompt to a language model, the answer comes back one token at a time. "
        "In this video, we follow a single request through the inference engine, and see how each token is made, "
        "why the first one takes longer than the rest, and what really limits the speed."),
        cues=dict(prompt="Every time you send", stream="one token at a time", follow="we follow a single request",
                  first="why the first one", limit="what really limits")),

    dict(id="s02", kicker="The basics", takeaway="One forward pass makes one token. Generation is that pass in a loop.", title="The generation loop", narration=(
        "First, your text is split into tokens, small pieces of words, and each one becomes a number. "
        "The model runs a forward pass over those tokens: dozens of transformer layers, each one mostly matrix multiplication. "
        "At the end, it gives a score to every token in its vocabulary. "
        "We turn those scores into probabilities, pick one token, add it to the sequence, and run the model again. "
        "One forward pass for every new token. This loop is called autoregressive generation."),
        cues=dict(split="your text is split", ids="becomes a number", forward="runs a forward pass",
                  layers="dozens of transformer layers", scores="gives a score", probs="into probabilities",
                  pick="pick one token", append="add it to the sequence", again="run the model again",
                  loop="This loop is called")),

    dict(id="s03", kicker="Two phases", takeaway="Prefill reads the whole prompt in parallel and fills the KV cache.", title="Phase 1: prefill", narration=(
        "But this loop has two very different phases. The first is called prefill. "
        "Here, the model reads your whole prompt at once. Every prompt token goes through every layer in parallel, "
        "as one big matrix multiplication. Along the way, each layer saves the keys and values it computed for every token. "
        "That saved memory is the K V cache. Prefill ends by producing the very first output token."),
        cues=dict(two="two very different phases", prefill="The first is called prefill", whole="reads your whole prompt",
                  parallel="in parallel", saves="each layer saves", kv="That saved memory", first="Prefill ends")),

    dict(id="s04", kicker="Two phases", takeaway="Decode runs once per output token and reuses the KV cache.", title="Phase 2: decode", narration=(
        "Then comes decode. Now the model makes one token per step. "
        "Each step processes only the newest token, and reuses the K V cache instead of recomputing the whole prompt. "
        "The new token's keys and values are added to the cache, the next token is picked, "
        "and the loop repeats until the model writes a stop token, or hits its length limit. "
        "Prefill happens once. Decode happens hundreds of times."),
        cues=dict(decode="Then comes decode", step="one token per step", newest="only the newest token",
                  reuse="reuses the K V cache", grow="are added to the cache", repeat="the loop repeats",
                  stop="a stop token", once="Prefill happens once", hundreds="Decode happens hundreds")),

    dict(id="s05", kicker="Latency", takeaway="Latency ≈ TTFT + TPOT × (N − 1). Prefill sets TTFT; decode sets TPOT.", title="TTFT and TPOT", narration=(
        "These two phases map onto the two numbers users actually feel. "
        "Time to first token, or T T F T, is the wait from sending the request to seeing the first word. "
        "It is mostly prefill, so it grows with the length of the prompt. "
        "Time per output token, or T P O T, is the gap between each token after that. It is set by decode. "
        "Put together, total latency is about T T F T, plus T P O T times the number of tokens after the first. "
        "Say the first token takes two hundred milliseconds, and every token after it takes twenty. "
        "Then a five hundred token answer takes about ten seconds."),
        cues=dict(numbers="two numbers users", ttft="Time to first token", grows="grows with the length",
                  tpot="Time per output token", decode="It is set by decode", total="total latency is about",
                  example="Say the first token", twenty="takes twenty", ten="about ten seconds")),

    dict(id="s06", kicker="The GPU", takeaway="Arithmetic intensity (ops per byte) decides whether compute or bandwidth runs out first.", title="Two resources", narration=(
        "So why are the two phases so different? A G P U has two resources that matter here. "
        "Compute: how many math operations it can do every second. "
        "And memory bandwidth: how many bytes it can move every second, from memory into the chips that do the math. "
        "Every operation has to wait for its data. The ratio of operations to bytes moved is called arithmetic intensity, "
        "and it decides which resource runs out first."),
        cues=dict(why="why are the two phases", gpu="two resources that matter", compute="Compute:",
                  bandwidth="And memory bandwidth", move="from memory into the chips", wait="has to wait for its data",
                  ratio="The ratio of operations", decides="it decides which")),

    dict(id="s07", kicker="The GPU", takeaway="Prefill reuses every weight across the whole prompt: compute-bound.", title="Prefill is compute-bound", narration=(
        "In prefill, every weight loaded from memory is used for every token in the prompt. "
        "Load it once, and multiply it by a thousand tokens. That is a lot of math for every byte. "
        "The math units are the bottleneck, so we say prefill is compute-bound."),
        cues=dict(weight="every weight loaded", once="Load it once", thousand="by a thousand tokens",
                  lot="a lot of math", bound="we say prefill")),

    dict(id="s08", kicker="The GPU", takeaway="Decode reads every weight for a single token: memory-bound.", title="Decode is memory-bound", narration=(
        "Decode is the opposite. To make one token, the G P U must read every weight in the model, plus the whole K V cache, "
        "and it uses each weight for just one token. "
        "Take an eight billion parameter model at sixteen bits. That is sixteen gigabytes to read for every single token. "
        "On a G P U with about three terabytes per second of bandwidth, that alone takes over five milliseconds, "
        "while the math units mostly sit idle. Decode is memory-bound."),
        cues=dict(opposite="Decode is the opposite", read="must read every weight", cache="plus the whole K V cache",
                  just="for just one token", model="Take an eight billion", gb="sixteen gigabytes",
                  bw="about three terabytes", ms="over five milliseconds", idle="mostly sit idle",
                  bound="Decode is memory-bound")),

    dict(id="s09", kicker="The roofline", takeaway="Below the ridge point you are limited by memory; above it, by compute.", title="The roofline", narration=(
        "We can put all of this on one chart, called the roofline. "
        "Across the bottom is arithmetic intensity. Up the side is the performance we can reach. "
        "On the left, performance climbs as intensity grows. Here we are limited by memory. "
        "On the right, it hits a flat ceiling. Here we are limited by compute. "
        "Decode sits low on the left slope. Prefill sits up on the flat roof. "
        "And the corner where the two lines meet is called the ridge point."),
        cues=dict(chart="one chart, called the roofline", x="Across the bottom", y="Up the side",
                  slope="On the left", memory="limited by memory", roof="On the right", compute="limited by compute",
                  decode="Decode sits low", prefill="Prefill sits up", ridge="the corner where")),

    dict(id="s10", kicker="Recap", takeaway="Make prefill cheaper to cut TTFT; move fewer bytes per token to cut TPOT.", title="What this means", narration=(
        "This one picture explains most of inference engineering. "
        "To cut the time to first token, make prefill cheaper, or skip it with prefix caching. "
        "To cut the time per output token, move fewer bytes per token with quantization, "
        "or get more work from every byte by batching many users together, or with speculative decoding. "
        "Those are the tools we meet next. For now, remember this: "
        "prefill is compute-bound, and sets T T F T. Decode is memory-bound, and sets T P O T."),
        cues=dict(picture="This one picture", ttft="To cut the time to first", prefix="prefix caching",
                  tpot="To cut the time per output", quant="with quantization", batch="by batching many users",
                  spec="speculative decoding", next="Those are the tools", remember="remember this",
                  r1="prefill is compute-bound", r2="Decode is memory-bound")),
]
