"""An interrupt requested while SLEEP executes.

REJ09B0152-0300 Table 5.2: SLEEP enters its power-down mode, and an interrupt
then selects the next mode. A request that arrives while the instruction runs
can't leave the CPU in the mode it slept from. Firmware that sleeps to change
the CPU clock depends on this whenever a button press meets that SLEEP.
"""

from diagnostic import Case
from .guest import image

# Each pass enters subactive mode, then returns to active mode through the
# SLEEP under test. The SSU runs from the system clock, so a transmission
# completes within the bounded poll in active mode and never in subactive.
# f800: whether every pass finished in active mode; f802: failed passes;
# f804: IRQ0 requests taken; f808: passes.
BODY = """
    mov.b #0x12, r0l
    mov.b r0l, @0xffb1:8
    mov.b #0xa2, r0l
    mov.b r0l, @0xffb1:8
    mov.b #1, r0l
    mov.b r0l, @0xffca:8
    sub.w r0, r0
    mov.w r0, @0xf802
    mov.w r0, @0xf804
    mov.w r0, @0xf808
    bset #4, @0xfffb:8
    mov.b #0x8c, r0l
    mov.b r0l, @0xf0e0
    mov.b #0x40, r0l
    mov.b r0l, @0xf0e1
    mov.b #0x86, r0l
    mov.b r0l, @0xf0e2
    mov.b #0x80, r0l
    mov.b r0l, @0xf0e3
    bset #0, @0xfff2:8
    bclr #0, @0xfff6:8
    bset #0, @0xfff3:8
    andc #0x7f, ccr
1:  mov.b #0xaf, r0l
    mov.b r0l, @0xfff0:8
    mov.b #0xeb, r0l
    mov.b r0l, @0xfff1:8
    sleep
    mov.b #0xa7, r0l
    mov.b r0l, @0xfff0:8
    mov.b #SYSCR2, r0l
    mov.b r0l, @0xfff1:8
    sleep
    mov.b #0x55, r0l
    mov.b r0l, @0xf0eb
    mov.b #40, r1l
2:  mov.b @0xf0e4, r0l
    btst #3, r0l
    bne 3f
    dec.b r1l
    bne 2b
    mov.w @0xf802, r0
    inc.w #1, r0
    mov.w r0, @0xf802
3:  mov.w @0xf808, r0
    inc.w #1, r0
    mov.w r0, @0xf808
    cmp.w #PASSES, r0
    bcs 1b
    sub.b r0l, r0l
    mov.w @0xf802, r2
    bne 4f
    mov.w @0xf804, r2
    beq 4f
    mov.b #1, r0l
4:  mov.b r0l, @0xf800
    mov.b #0xa5, r0l
    mov.b r0l, @0xff20
9:  bra 9b
direct:
    rte
irq0:
    bclr #0, @0xfff6:8
    push.w r0
    mov.w @0xf804, r0
    inc.w #1, r0
    mov.w r0, @0xf804
    pop.w r0
    rte
"""


def presses(count):
    """Presses spaced unevenly, so they fall at every point of a 1.5 ms pass."""
    lines, at = [], 20_000
    for i in range(count):
        lines.append(f"{at},buttons,0,1,0\n{at + 1_500},buttons,0,0,0\n")
        at += 3_100 + 397 * i % 1_500
    return "".join(lines)


def cases():
    source = ("REJ09B0152-0300 (H8/38602R group hardware manual): "
              "https://www.renesas.com/en/document/mah/h838602r-group-hardware-manual "
              "Table 5.2, §5.3.5")
    yield Case(
        "power-sleep-request-direct",
        image(BODY.replace("SYSCR2", "0xeb").replace("PASSES", "1200"), {13: "direct", 16: "irq0"}),
        {"ram": {"f800": "01", "ff20": "a5"}},
        presses(700),
        evidence={
            "kind": "documented", "source": source,
            "question": "Does a direct transition from subactive to active mode complete when IRQ0 "
                        "is requested while its SLEEP executes?",
            "limitation": "f802, f804 and f808 hold failed passes, requests and passes for "
                          "diagnosis; only the outcome at f800 is asserted.",
        },
        milliseconds=3000,
    )
