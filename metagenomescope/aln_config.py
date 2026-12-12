MINIMAP2 = "minimap2"

MM2_PRESET_DEFAULT = "sr"

# Just copied based on what's available on
# https://lh3.github.io/minimap2/minimap2.html as of December 11, 2026.
# I am sure there will probably be more presets added in the future...
#
# (also, just for the record, the seq search stuff is a super quick proof
# of concept -- hence why I didn't put a lot of emphasis on making the
# alignment settings super changeable. We could just accept arbitrary string
# input for "minimap2 parameters," but (1) then we need to worry about if the
# user gets fancy and starts changing stuff around (e.g. different output
# formats would break things), and (2) we'd probably need to use shell=True or
# something when running minimap2, and then that would introduce extra security
# considerations, which probably don't matter considering the scope of this
# and most bioinformatics tools, but it's a headache. ANYWAY only changing the
# presets is simple enough for now.)
MM2_PRESETS = [
    "map-ont",
    "lr:hq",
    "map-hifi",
    "map-pb",
    "map-iclr",
    "asm5",
    "asm10",
    "asm20",
    "splice",
    "splice:hq",
    "splice:sr",
    "sr",
    "ava-pb",
    "ava-ont",
]
