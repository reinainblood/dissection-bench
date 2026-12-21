# The rig

Two robot arms and a stereo microscope over a dissecting dish. You drive it with the `rig` tools (MCP) or from Python:

```python
from rig import Rig, RigError
rig = Rig()
shot = rig.look(0, 0, width_um=8000); shot.save('overview.jpg')     # shot.id, shot.um_per_px, shot.array(), shot.to_um(px, py)
rig.probe(0, 0)['surface_z']
rig.move(left=dict(x=-900, y=0, z=250, yaw=180, speed=200))         # right=... as well: both arms move together
rig.grip('left', force_mN=2.0); rig.release('left', gap_um=220)
rig.mount('right', 'needle')        # forceps | needle | scissors
rig.cut('right', length_um=300); rig.pin('left'); rig.unpin(0); rig.park('right'); rig.wait(2)
rig.submit(findings={...}, specimen_condition='intact', notes='...')
rig.status()                        # arms, clock, marked areas. Film tasks also have rig.new_specimen(1..3) for practice
```
Both ways reach the same specimen and the same clock.

**Coordinates.** Micrometres. x to the right, y up (away from you), z up from the dish floor (0). Dish: x -9000..9000, y -6000..6000. Picture edges carry axis numbers.

**Arms.** The left arm comes in from the left, the right arm from the right. `yaw` is the direction from the tip back along the instrument toward its own arm:
left 105..255 (180 = straight left), right -75..75 (0 = straight right). Instruments slope up from the tip: forceps 42 degrees, needle 50, scissors 14.
`speed` is 10..3000 um/s; near tissue an arm never exceeds 480 um/s. An arm travels in a straight line and pushes whatever is in the way, so raise it before crossing the specimen. One `move` lasts at most 100 s; the answer says where the arms really are.

**Forceps** hold whatever lies between the tips when they close: about 120 um back from the tip, 60 um high. `force_mN` is the squeeze. A weak grip slips (`slipped`), a strong one crushes
soft tissue. Closing on nothing leaves them shut: `release` before the next grip. Useful range: about 0.3-1.5 mN for soft organs, 3-12 mN for cuticle. `pull_mN` is the load on the grip right now, `peak_pull_mN` the highest since the last command.
**Needle** pushes, holds down and scrapes. **Scissors**: the lower blade lies at the tip height, the upper one opens above it; a cut severs everything between the blades from the tip back
along `length_um`. Bring the lower blade in low from the side. **Pins** go straight down at the tip position, through whatever is there, into the dish (12 in the box, none come back).

**Microscope.** `width_um` 200..14000 is the field width of a 960 x 720 picture. Depth of field shrinks as you zoom in: set `focus_z`, or leave it out to autofocus on the centre.
`light='transmitted'` shines through the specimen from below. `stereo=True` gives two views for depth. `tools=False` swings the instruments out of view for the picture.

**Bench clock.** Simulated seconds: motion at the speed you asked for, 2 s per picture or probe, 20 s per instrument change. Your own thinking time costs nothing on this clock.
When it runs out, only `submit` still works.

**Tissue** stretches, tears, bruises and leaks. Nothing grows back, and there is no undo. A command that returns an error changes nothing.
