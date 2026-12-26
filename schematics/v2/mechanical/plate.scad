// Mounting plate for the v2 water tank sensor enclosure.
// Sits on the 6 mm floor bosses, carries the PCB and the charger, and locates the battery,
// which stands on the box floor in the rectangular opening.
//
// Units mm. Origin = centre of the inside of the box, +y = top end wall, -y = cable wall.
// z = 0 is the underside of the plate (6 mm above the box floor).
// Measurements: enclosure.md. Print flat, this way up, no supports. PETG or ASA, not PLA.

/* [Box] */
box = [144, 223];
margin = 2;                 // gap to the wall, all round
boss_h = 6;
long_boss = [64, [30.75, 80.75]];     // x, y of the bosses used for plate screws
corner_post = [20, 10];
mid_post = [10, 14];
post_gap = 2;
gland_x = 40;               // cable openings at +/- this
gland_notch = [28, 19.5];   // width, depth from the wall: room for locknuts and an M12 body

/* [Plate] */
t = 3;
screw_d = 3.7;              // plate to boss: clears M3 and 3.5 mm self-tappers

/* [PCB: must match W, H and HOLES in tools/pcb/build_board.py] */
pcb = [100, 82];
pcb_top_y = 98;             // box y of the board's top (antenna) edge
pcb_holes = [[4, 4], [96, 4], [4, 62], [96, 62]];
rest_x = [6.3, 25, 42.9, 60.8, 92.7];   // rests under the terminal blocks' front edge
standoff_h = 6;
standoff_d = 8;
standoff_hole = 2.7;        // 2.7: M3 cuts its own thread. 4.0: M3 heat-set insert

/* [Battery] */
bat = [98, 43, 52];
bat_gap = 1;                // each side
bat_y = -43.5;              // centre
collar_h = 15;              // above the plate
collar_w = 2.4;
strap = [22, 4];            // slots for a 20 mm hook-and-loop strap over the battery

/* [Charger SDLA12TA] */
chg = [46, 20];
chg_gap = 0.5;
chg_y = -86;
chg_lift = 4;               // clearance under the board
chg_lip = 3;
chg_holes = [];             // e.g. [[-20,-7],[20,7]]: screw posts, from the charger's centre
chg_hole_d = 2.2;

/* [Preview] */
show_parts = false;         // ghost board, battery and charger; never in the STL

$fn = 48;
e = 0.01;

module slot(size) { square(size, center = true); }

function pcb_xy(p) = [p[0] - pcb[0] / 2, pcb_top_y - p[1]];

module outline() difference() {
    square([box[0] - 2 * margin, box[1] - 2 * margin], center = true);
    for (sx = [-1, 1]) {
        translate([sx * box[0] / 2, 0])
            offset(r = 2) square([2 * (mid_post[0] + post_gap - 2), mid_post[1] + 2 * post_gap - 2], center = true);
        for (sy = [-1, 1]) translate([sx * box[0] / 2, sy * box[1] / 2])
            square([2 * (corner_post[0] + post_gap), 2 * (corner_post[1] + post_gap)], center = true);
        translate([sx * gland_x, -box[1] / 2]) square([gland_notch[0], 2 * gland_notch[1]], center = true);
    }
}

module openings() {
    for (sx = [-1, 1], sy = [-1, 1], y = long_boss[1])
        translate([sx * long_boss[0], sy * y]) circle(d = screw_d);
    translate([0, bat_y]) square([bat[0] + 2 * bat_gap, bat[1] + 2 * bat_gap], center = true);
    // battery strap
    for (s = [-1, 1])
        translate([0, bat_y + s * (bat[1] / 2 + bat_gap + collar_w + 1 + strap[1] / 2)]) slot(strap);
    // window below the ESP32 antenna
    translate(pcb_xy([44, 6])) square([32, 12], center = true);
    // zip ties: over the charger, and for cables either side of the battery
    for (x = [-15, 15], s = [-1, 1])
        translate([x, chg_y + s * (chg[1] / 2 + chg_gap + 2)]) slot([3.5, 2]);
    for (sx = [-1, 1], x = [56, 63]) translate([sx * x, bat_y]) slot([2, 4]);
}

module post(h, d, hole) difference() {
    cylinder(h = h, d = d);
    translate([0, 0, -t - e]) cylinder(h = h + t + 1, d = hole);
}

module plate() {
    difference() {
        linear_extrude(t) difference() { outline(); openings(); }
        for (p = pcb_holes) translate(concat(pcb_xy(p), [-e])) cylinder(h = t + 1, d = standoff_hole);
        for (p = chg_holes) translate([p[0], chg_y + p[1], -e]) cylinder(h = t + 1, d = chg_hole_d);
    }
    translate([0, 0, t - e]) {
        for (p = pcb_holes) translate(pcb_xy(p)) post(standoff_h + e, standoff_d, standoff_hole);
        for (x = rest_x) translate(pcb_xy([x, 80])) cylinder(h = standoff_h + e, d = 4);
        // battery collar
        translate([0, bat_y, 0]) linear_extrude(collar_h) difference() {
            square([bat[0] + 2 * (bat_gap + collar_w), bat[1] + 2 * (bat_gap + collar_w)], center = true);
            square([bat[0] + 2 * bat_gap, bat[1] + 2 * bat_gap], center = true);
        }
        // charger: a corner ledge with a lip at each corner
        translate([0, chg_y, 0]) {
            in = [chg[0] + 2 * chg_gap, chg[1] + 2 * chg_gap];
            for (sx = [-1, 1], sy = [-1, 1]) scale([sx, sy, 1]) difference() {
                translate([in[0] / 2 - 2.5, in[1] / 2 - 2.5, 0]) cube([4.5, 4.5, chg_lift + chg_lip]);
                translate([0, 0, chg_lift]) cube([in[0] / 2, in[1] / 2, chg_lip + 1]);
            }
            for (p = chg_holes) translate(p) post(chg_lift, 5, chg_hole_d);
        }
    }
}

module ghosts() {
    color("green") translate([-pcb[0] / 2, pcb_top_y - pcb[1], t + standoff_h]) cube([pcb[0], pcb[1], 1.6]);
    color("steelblue") translate([-bat[0] / 2, bat_y - bat[1] / 2, -boss_h]) cube(bat);
    color("orange") translate([-chg[0] / 2, chg_y - chg[1] / 2, t + chg_lift]) cube([chg[0], chg[1], 1.6]);
}

color("lightgrey") plate();
if (show_parts) ghosts();
