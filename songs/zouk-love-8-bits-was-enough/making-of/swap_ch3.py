"""Channel 3 switches between the pad and the bass: take base-pad.mod and, for the chorus orders, copy
channel 3 of base-bass.mod into it. Both were rendered from the same kit (slot 2 bass 4, slot 4 pad)
and the same form, so their patterns line up order by order. Writes base.mod for add_voice.py."""
BASS_ORDERS = {6, 7, 10, 11, 15, 16}   # the choruses (form: intro 12, intro 4, verse 8, chorus 8, ...)

pad = bytearray(open("base-pad.mod", "rb").read())
bass = open("base-bass.mod", "rb").read()
assert pad[950] == bass[950] == 19 and list(pad[952:971]) == list(range(19)) == list(bass[952:971])
assert pad[:1084 + 19 * 1024][:950] == bass[:950], "same kit expected"
for order in BASS_ORDERS:
    for row in range(64):
        o = 1084 + order * 1024 + row * 16 + 2 * 4
        pad[o:o + 4] = bass[o:o + 4]
open("base.mod", "wb").write(bytes(pad))
print("base.mod: pad on channel 3, bass in orders", sorted(BASS_ORDERS))
