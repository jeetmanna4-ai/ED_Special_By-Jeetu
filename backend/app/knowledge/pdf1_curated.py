"""
Verified structured Engineering Drawing knowledge distilled from ALL 377 pages of:
  PDF 1: Textbook of Engineering Drawing, Second Edition (K. Venkata Reddy, BS Publications).
Includes page-verified concepts, mathematical formulas, construction procedures,
diagram inspection observations (including low-OCR worksheet/figure plates),
worked examples, common mistakes, and verification rules.
"""

from typing import List
from .schemas import KnowledgeTopicEntry

PDF1_SOURCE_LABEL = "PDF 1 — Textbook of Engineering Drawing, 2nd Ed. (K. Venkata Reddy)"


def get_pdf1_curated_entries() -> List[KnowledgeTopicEntry]:
    return [
        KnowledgeTopicEntry(
            entry_id="pdf1_scales",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapter 3: Scales (pp. 42–53; Papers pp. 366–377)",
            topic="scales",
            subtopic="Plain, Diagonal, Vernier (Direct & Retrograde), Comparative, Scale of Chords",
            page_numbers=[42, 43, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 366, 367, 368, 369, 370, 371, 372, 373, 374, 375],
            concepts_definitions=(
                "Representative Fraction (R.F.) is the dimensionless ratio of drawing length to true object length in identical units. "
                "Plain scales represent two consecutive units (e.g., m & dm); diagonal scales represent three consecutive units or 100x subdivision via similar triangles; "
                "vernier scales achieve fine fractional readings via direct (n vsd = n-1 msd) or retrograde (n vsd = n+1 msd) verniers; "
                "comparative scales pair two different unit systems with identical R.F.; scale of chords transfers/measures angles using chord length c = 2R sin(theta/2)."
            ),
            construction_principles=(
                "Always place the primary '0' mark at the right boundary of the first main division so main units increase rightward from 0 (0, 1, 2...) "
                "and subdivisions increase leftward from 0 (0..10). Length of Scale L = R.F. * Max Capacity (cm), kept strictly near 15-20 cm."
            ),
            methods=[
                {"name": "Plain Scale Line Division", "rule": "Draw inclined ray downward-right from left end (or endpoint A), step n equal marks, join nth mark to scale end and drop parallel projectors."},
                {"name": "Diagonal Scale Similar Triangles", "rule": "Erect 10 equidistant horizontal tracks above bar AB; connect diagonal from bottom-left (1st sub-division) to top-next so kth track shifts by k/10 of one sub-division."},
                {"name": "Direct & Retrograde Vernier", "rule": "Direct: divide (n-1) MSD into n VSD, LC = 1 MSD - 1 VSD, numbered leftward/same sense; Retrograde: divide (n+1) MSD into n VSD, LC = 1 VSD - 1 MSD."},
                {"name": "Area / Volume to Linear R.F.", "rule": "For map area A_map = k * A_actual, linear R.F. = sqrt(A_map / A_actual); for volume V_model / V_actual, linear R.F. = cbrt(V_model / V_actual)."},
            ],
            step_by_step_procedures=[
                "1. Compute R.F. as dimensionless fraction (converting cm/m/km/mi/ha cleanly; square-root area ratios, cube-root volume ratios).",
                "2. Calculate Length of Scale L = R.F. * Max Capacity in cm (typically ~15 cm).",
                "3. Draw horizontal scale bar of length L cm, sub-divide into N primary divisions leaving '0' after first primary block.",
                "4. Sub-divide the left primary block (0 to left edge) into secondary divisions using an acute inclined ray on the right side.",
                "5. For diagonal scale, draw 10 equidistant horizontal lines above bar and connect slanted diagonals across the left block.",
                "6. Label primary unit right, secondary unit left, R.F. centered below bar, and mark target reading cleanly using extension projectors & dimension arrows above bar.",
            ],
            formulas=[
                "R.F. = Length on Drawing / Actual Length (same units)",
                "Linear R.F. (Area Map) = sqrt(Map Area / Actual Area); 1 hectare = 10,000 m^2",
                "Linear R.F. (Volume) = (Model Volume / Actual Volume)^(1/3)",
                "Length of Scale (cm) = R.F. * Max Length * (cm per max_unit)",
                "Direct Vernier: n VSD = (n - 1) MSD -> LC = 1 MSD / n",
                "Retrograde Vernier: n VSD = (n + 1) MSD -> LC = 1 VSD - 1 MSD",
                "Scale of Chords: Chord(theta) = 2 * R * sin(theta / 2)",
            ],
            geometrical_relationships=[
                "Similar triangles along diagonal lines guarantee horizontal offset equals (row / rows) * sub-division width.",
                "Area scale factor scales by R.F.^2 while linear drawing lengths scale strictly by R.F.",
            ],
            worked_examples=[
                {"problem": "Plain scale RF 1:20000 to show 5 km and mark 4.6 km", "page": 44, "notes": "Fig. 3.2: L=25 cm, 5 divisions, 0 after first km, 10 hm leftward."},
                {"problem": "Area 144 sq cm = 36 sq km diagonal scale", "page": 48, "notes": "Linear R.F. = sqrt(144 cm^2 / (36 * 10^10 cm^2)) = 1/50000."},
                {"problem": "Diagonal scale RF 1:32,00,000 up to 400 km marking 257 km & 333 km", "page": 366, "notes": "Model Paper 1 Q1: strip comma formatting 32,00,000 -> 3200000."},
            ],
            diagram_inspection_notes=[
                "Pages 44-52 Fig. 3.2-3.11: '0' sits between subdivisions (left) and primary units (right); numbering left of 0 should not crowd fractional decimals unless required.",
                "Page 49 Fig. 3.9: Target reading markers sit ABOVE the scale bar using thin vertical projectors, keeping R.F. and 'LENGTH OF THE SCALE' below the inclined division ray.",
                "Page 51 Fig. 3.11: Retrograde vernier extends left beyond main 0 mark with vernier ticks increasing rightward-to-left (0, 5, 10).",
            ],
            common_mistakes=[
                "Forgetting square root for map area or cube root for model volume before computing linear R.F.",
                "Placing '0' at the far left corner instead of after the first main division.",
                "Placing units directly inside construction text or substituting default readings (e.g., 4.7) instead of summed compound reading (e.g., 6 m 9 dm = 6.9 m).",
            ],
            verification_methods=[
                "Verify L = R.F. * Max Capacity is strictly in cm and positive.",
                "Verify plotted target fraction (target / max_capacity) matches geometric span (P2_x - P1_x) / (B_x - A_x) to 1e-4.",
            ],
            interpretation_patterns=[
                "R.F., representative fraction, plain scale, diagonal scale, vernier, retrograde, comparative scale, scale of chords, hectare, sq cm.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf1_conics",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapter 4: Geometrical Constructions — Conic Sections (pp. 70–79, 86–98)",
            topic="conics",
            subtopic="Ellipse, Parabola, Hyperbola (Eccentricity, Concentric Circle, Rectangle, Arcs of Circles, Tangent Method, Rectangular Hyperbola)",
            page_numbers=[70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 86, 87, 88, 89, 90, 91, 92, 93, 94, 95, 96, 97, 98],
            concepts_definitions=(
                "A conic section is the locus of a point moving in a plane such that its distance from a fixed point (Focus F) bears a constant ratio (Eccentricity e) "
                "to its perpendicular distance from a fixed straight line (Directrix DD'). Ellipse: e < 1; Parabola: e = 1; Hyperbola: e > 1."
            ),
            construction_principles=(
                "Select method strictly matching given inputs: Focus-Directrix (when focus distance & e given), Arcs of Circles / Intersecting Arcs or Concentric Circle or Rectangle (when major/minor axes 2a, 2b given), "
                "Tangent Method (triangle envelope with axis extension VC = OV = h when base & height given for parabola), Rectangular Hyperbola (xy = const through given point with orthogonal asymptotes)."
            ),
            methods=[
                {"name": "Concentric Circle Method (Ellipse)", "rule": "Draw concentric circles of diameters 2a (major) and 2b (minor); draw 12 radial rays; intersect outer vertical and inner horizontal projectors."},
                {"name": "Arcs of Circles Method (Ellipse)", "rule": "Locate foci F1, F2 at c = sqrt(a^2 - b^2) from center O using radius = a from minor-axis end C; mark points 1..k between F1 and O; strike arcs of radius A-1 from F1 & F2 and B-1 from F2 & F1."},
                {"name": "Tangent Method (Parabola)", "rule": "Base AB (width w), midpoint C, axis CD = h, extend CD -> E with DE = h; join EA, EB; divide EA (1..N up) and EB (1'..N' down); join 1-1', 2-2'... and draw smooth parabola tangent to every line."},
                {"name": "Rectangle / Oblong Method (Ellipse & Parabola)", "rule": "Inscribe ellipse/parabola inside bounding rectangle; divide half-base and side equally into N parts; join apex/axis endpoints to intersect rays."},
                {"name": "Focus-Directrix General Method", "rule": "Locate Vertex V dividing DF in ratio e:1; drop VE = VF perpendicular at V; draw slant line through D-E; intersect vertical ordinates with compass arcs radius = ordinate height from F."},
            ],
            step_by_step_procedures=[
                "1. Identify conic type and requested construction method cleanly from problem wording.",
                "2. For Ellipse Arcs of Circles: draw AB = 2a, bisect at O with CD = 2b; with center C and radius a = OA mark F1, F2 on AB; divide F1-O into points 1..n and strike intersecting pairs (A-1 with B-1) in all 4 quadrants.",
                "3. For Parabola Tangent Method: draw base AB = w, vertical axis OV = h, extend V to C with VC = h, join AC & BC, divide AC into N parts upward and CB downward, join i-i' tangents.",
                "4. Draw Normal & Tangent at any curve point P using standard focal/directrix perpendicular rule (for Focus-Directrix: join PF, draw perpendicular at F to hit Directrix at T -> TP is Tangent).",
            ],
            formulas=[
                "Eccentricity e = distance(P, F) / distance(P, Directrix)",
                "Ellipse foci offset: c = sqrt(a^2 - b^2) where a = major/2, b = minor/2",
                "Hyperbola foci offset: c = sqrt(a^2 + b^2); difference of focal radii |PF2 - PF1| = 2a",
                "Parabola Tangent Triangle height: OC = 2 * OV = 2 * h",
                "Rectangular Hyperbola asymptotes angle = 90 deg; P_x * P_y = const",
            ],
            geometrical_relationships=[
                "Every point constructed by Concentric Circles or Arcs of Circles satisfies (x/a)^2 + (y/b)^2 = 1.",
                "For Parabola Tangent Method with N even divisions, middle tangent (N/2)-(N/2)' passes horizontally through Vertex V at exact y = h.",
            ],
            worked_examples=[
                {"problem": "Parabola by Tangent Method", "page": 74, "notes": "Fig. 4.31: Divide AE and BE equally and draw smooth tangent envelope."},
                {"problem": "Ellipse by Arcs of Circles & Concentric Circles", "page": 86, "notes": "Pages 86-90 Figs. 4.49-4.53 cover F1, F2 focal arc intersections, concentric circles, oblong, and trammel."},
                {"problem": "Rectangular Hyperbola through P(30, 40)", "page": 76, "notes": "Fig. 4.35: Orthogonal asymptotes OA, OB; radiate rays through P onto box lines."},
            ],
            diagram_inspection_notes=[
                "Pages 74, 86-98: Keep thin 2H construction/envelope tangents and focal arcs clearly distinct from the bold continuous HB conic profile; expand sheet margins for wide focal arcs.",
                "Visual check p. 88 vs 89: carefully verify major/minor numbers directly (90x55 vs 120x80 across separate worked examples).",
            ],
            common_mistakes=[
                "Confusing Ellipse Concentric Circle method with Arcs of Circles method when Arcs of Circles is explicitly asked.",
                "In Parabola Tangent Method, numbering both legs AC and CB in the same upward direction instead of opposite directions (1..N up AC, 1'..N' down CB).",
                "Letting wide arc constructions clip outside a fixed 2D border.",
            ],
            verification_methods=[
                "Substitute generated Ellipse (x,y) points into (x/a)^2 + (y/b)^2 = 1 (residual < 1e-3).",
                "Verify middle tangent chord in Tangent Method touches vertex V horizontally.",
            ],
            interpretation_patterns=[
                "ellipse, parabola, hyperbola, concentric circle, arcs of circles, intersecting arcs, tangent method, focus directrix, eccentricity, rectangular hyperbola, oblong.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf1_curves",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapter 4: Special Engineering Curves — Cycloidal, Involutes, Spirals, Helix (pp. 79–86, 98–104)",
            topic="curves",
            subtopic="Cycloid, Epicycloid, Hypocycloid, Involute (Circle & Polygon), Archimedean & Logarithmic Spirals, Helix",
            page_numbers=[79, 80, 81, 82, 83, 84, 85, 86, 98, 99, 100, 101, 102, 103, 104],
            concepts_definitions=(
                "Cycloidal curves are traced by a generating point P on the circumference of a rolling circle (radius r) rolling without slipping along a straight directing line (Cycloid, length pi*D) "
                "or outside/inside a directing circle (radius R: Epicycloid/Hypocycloid with included angle theta = (r/R)*360 deg). "
                "An Involute is traced by the free end of a taut string unwound from a circle (length pi*D) or regular polygon."
            ),
            construction_principles=(
                "Divide rolling perimeter or 12 equal stations (30 deg increments) cleanly; match rolling arc stations C1..C12 to equidistant ground/sector stations and strike compass arcs of radius r = D/2 from each center Ck onto station arc k."
            ),
            methods=[
                {"name": "Cycloid (12-Division Method)", "rule": "Base line = pi*D divided into 12 equal parts; locus of center line at height r; from C1..C12 strike radius r arcs onto horizontal projectors 1'..12'."},
                {"name": "Epicycloid & Hypocycloid", "rule": "Sector angle theta = (r/R)*360 deg; center locus arc has radius R+r (Epi) or R-r (Hypo); strike radius r from C1..C12 onto concentric station arcs."},
                {"name": "Involute of Circle & Polygon", "rule": "Draw circumference pi*D (or perimeter n*s), divide into 12 (or n) parts, draw tangent rays 1..k with unwrapped arc length k*(pi*D/12)."},
                {"name": "Normal & Tangent to Cycloid", "rule": "With radius r and point P cut center locus at C; drop vertical from C to base at N (contact point) -> PN is Normal, perpendicular is Tangent."},
            ],
            step_by_step_procedures=[
                "1. Draw generating circle of diameter D = 2r and divide circumference into 12 equal parts (1..12).",
                "2. Calculate directing path length: pi*D for cycloid/circle-involute, or sector angle theta = (r/R)*360 deg for epicycloid/hypocycloid.",
                "3. Divide directing path & center locus into 12 matching stations (C1..C12).",
                "4. From each center Ck, swing compass arc of radius r to intersect corresponding station locus line/arc to obtain Pk.",
                "5. Join P0..P12 with a smooth HB French curve.",
            ],
            formulas=[
                "Cycloid directing length = pi * D = 2 * pi * r",
                "Epicycloid / Hypocycloid sector angle theta = (r / R) * 360 deg",
                "Special Hypocycloid: when D = R (r = R/2), curve degenerates to a straight diameter across the directing circle",
                "Circle Involute arc step k = k * (pi * D / 12)",
                "Archimedean Spiral: r(theta) = r_0 + (pitch / (2*pi)) * theta",
                "Cylindrical Helix pitch advancement: z(theta) = (pitch / (2*pi)) * theta",
            ],
            geometrical_relationships=[
                "Normal at any involute point P is tangent to the generating circle/corner of the polygon.",
                "At each step k, instantaneous contact center lies at station k on the directing path.",
            ],
            worked_examples=[
                {"problem": "Cycloid diameter 50 mm with normal/tangent", "page": 81, "notes": "Fig. 4.41: Base length 157.08 mm divided into 12 equal stations."},
                {"problem": "Epicycloid & Hypocycloid (r=20, R=100)", "page": 102, "notes": "Fig. 4.68 note: book text eq printed (20/75)*360 typo for diagram's R=100 -> correct 72 deg; always recompute (r/R)*360."},
            ],
            diagram_inspection_notes=[
                "Pages 81-84 & 99-102: Station labels C1..C12 sit along center locus while horizontal/circular station lines pass through 1..12 of initial circle.",
                "Page 103 Exercise 4: OCR printed '700' where typesetting dropped superscript degree symbol -> actual angle is 70 deg.",
            ],
            common_mistakes=[
                "Using theta = (R/r)*360 instead of (r/R)*360 for Epicycloid/Hypocycloid sector angle.",
                "Winding tangent rays backward instead of opposite to unwinding direction in Involutes.",
            ],
            verification_methods=[
                "Check base length = pi*D (residual < 0.01 mm) and sector angle theta = (r/R)*360.",
            ],
            interpretation_patterns=[
                "cycloid, epicycloid, hypocycloid, involute, rolling circle, directing circle, archimedean spiral, logarithmic spiral, helix, conical helix.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf1_points",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapter 5: Orthographic Projections — Quadrants & Points (pp. 105–112)",
            topic="points",
            subtopic="Four Quadrants, First-Angle vs Third-Angle Projection, Point Projections & Traces",
            page_numbers=[105, 106, 107, 108, 109, 110, 111, 112],
            concepts_definitions=(
                "Two principal reference planes, Vertical Plane (VP) and Horizontal Plane (HP), intersect at XY reference line forming four quadrants (1st..4th). "
                "To unfold onto flat 2D paper, HP is ALWAYS rotated 90 deg clockwise around XY (so portion in front of VP moves BELOW XY and behind VP moves ABOVE XY)."
            ),
            construction_principles=(
                "1st Quadrant: Above HP, In Front of VP -> FV above XY, TV below XY. "
                "2nd Quadrant: Above HP, Behind VP -> Both FV & TV above XY. "
                "3rd Quadrant: Below HP, Behind VP -> FV below XY, TV above XY. "
                "4th Quadrant: Below HP, In Front of VP -> Both FV & TV below XY. "
                "BIS standard uses First-Angle projection exclusively unless Third-Angle is stated; labels use a' for Front View (on VP) and a for Top View (on HP)."
            ),
            methods=[
                {"name": "Four-Quadrant Orthographic Unfolding", "rule": "Establish XY reference line; draw single vertical projector through x; plot z height as a' (above XY if z>0, below if z<0) and y depth as a (below XY if in front y>0, above if behind y<0)."},
            ],
            step_by_step_procedures=[
                "1. Draw horizontal XY reference line cleanly across the sheet.",
                "2. Identify quadrant and exact signed HP (z) & VP (y) positions from question.",
                "3. Draw a thin 2H vertical projector perpendicular to XY at x.",
                "4. Mark Front View a' at |z| above XY (above HP) or below XY (below HP), or on XY (in HP).",
                "5. Mark Top View a on the same projector at |y| below XY (in front of VP) or above XY (behind VP), or on XY (in VP).",
                "6. Add thin dimension lines outside views and outside leader callouts ('Front View (a')', 'Top View (a)', 'XY Reference Line').",
            ],
            formulas=[
                "First-Angle unfolding: y_2d(a') = +z (above HP > 0), y_2d(a) = -y (in front of VP > 0)",
                "Collinearity invariant: x(a') = x(a) along vertical projector perpendicular to XY",
            ],
            geometrical_relationships=[
                "In Q2 (Above HP, Behind VP) and Q4 (Below HP, In Front of VP), FV and TV share the same side of XY; place HP and VP dimension lines on opposite left/right sides to avoid overlap.",
            ],
            worked_examples=[
                {"problem": "Points A, B, C, D in all 4 quadrants and on planes", "page": 110, "notes": "Fig. 5.14-5.17 demonstrate exact positions and conventions including 0 mm on HP/VP."},
            ],
            diagram_inspection_notes=[
                "Pages 108-112: Lowercase primed notation (a', b', c') strictly denotes Front View; unprimed lowercase (a, b, c) strictly denotes Top View; uppercase A, B, C denote 3D object points.",
                "Page 107 & p. 23: Always maintain First-Angle symbol standard; never invent Third-Angle unless requested.",
            ],
            common_mistakes=[
                "Leaving VP position at default 'in_front' when the question states 'behind VP', or reversing 2nd vs 4th quadrant view placements.",
                "Using uppercase letters or omitting prime on Front View point labels.",
            ],
            verification_methods=[
                "Check x(a') == x(a) and verify sign of y_2d(a') matches Above/Below HP and sign of y_2d(a) matches In Front/Behind VP.",
            ],
            interpretation_patterns=[
                "point, above hp, below hp, in hp, on hp, in front of vp, behind vp, in vp, on vp, first quadrant, second quadrant, third quadrant, fourth quadrant.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf1_lines",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapter 5: Projection of Straight Lines & Traces (pp. 113–129; Papers pp. 366–377)",
            topic="lines",
            subtopic="Inclined to One/Both Planes, Rotating-Line Method, Apparent Angles (alpha, beta), Traces (HT & VT)",
            page_numbers=[113, 114, 115, 116, 117, 118, 119, 120, 121, 122, 123, 124, 125, 126, 127, 128, 129, 366, 369, 370, 374, 375],
            concepts_definitions=(
                "An oblique straight line inclined at true angles theta to HP and phi to VP shows foreshortened lengths in both Front View (EL) and Top View (PL) making apparent angles alpha > theta and beta > phi with XY. "
                "The Horizontal Trace (HT) is where the line/extension meets HP (z=0; located by extending FV to h' on XY and projecting to TV line); "
                "the Vertical Trace (VT) is where the line/extension meets VP (y=0; located by extending TV to v on XY and projecting to FV line)."
            ),
            construction_principles=(
                "For standard Rotating-Line Method (TL, theta, phi given): fix a', a -> draw true-length rays at theta (FV) and phi (TV) -> locate loci of b' & b -> project EL and PL onto initial lines -> swing compass arcs to loci to find b' & b. "
                "For Inverse Apparent-Angle Problems (TL, alpha, beta given): dx = TL / sqrt(1 + tan^2(alpha) + tan^2(beta)), giving FV = dx*sec(alpha), TV = dx*sec(beta), sin(theta) = dz/TL, sin(phi) = dy/TL. "
                "For Trace Constraints (e.g., VT fixed at z_VT with End A at z_A): collinearity along FV requires x_A - x_v = (z_A - z_VT)/tan(alpha), which uniquely determines y_A = tan(beta) * (x_A - x_v) unless y_A was already fixed differently (contradiction check!)."
            ),
            methods=[
                {"name": "Rotating-Line Method (Forward: TL, theta, phi)", "rule": "Draw TL*sin(phi) & TL*sin(theta) loci; project ends of TL lines to obtain Plan Length and Elevation Length arcs to intersect loci at b and b'."},
                {"name": "Inverse Apparent-Angles + Trace Collinearity (TL, alpha, beta, VT)", "rule": "Compute dx = TL/sqrt(1+tan^2(alpha)+tan^2(beta)); fix v/VT line collinear with a'b' at angle alpha to determine exact VP distance of A when unstated, then reverse-rotate b' & b to loci to obtain theta & phi."},
                {"name": "Trapezoidal Method for Traces", "rule": "Erect perpendiculars a'A1 = y_A and b'B1 = y_B at FV (or aA2 = z_A and bB2 = z_B at TV); join A1B1 to locate TL and trace intersections."},
                {"name": "TL + FV Length + Apparent Angle alpha (Model Paper 5/9)", "rule": "dx = FV*cos(alpha), dz = FV*sin(alpha), dy = sqrt(TL^2 - FV^2), or when FV & phi given: dy = FV*tan(phi), TL = FV/cos(phi)."},
            ],
            step_by_step_procedures=[
                "1. Distinguish true inclinations (theta to HP, phi to VP) carefully from apparent angles (alpha of FV to XY, beta of TV to XY) — NEVER swap them.",
                "2. Check geometric validity: theta + phi <= 90 deg; check trace & quadrant consistency before drawing.",
                "3. Locate XY reference line, initial end projections a', a (computing y_A from VT collinearity if unstated and VT given).",
                "4. Construct FV a'b' (at alpha, length FV) and TV ab (at beta, length TV) aligned on identical vertical projector x(b') == x(b).",
                "5. Reverse-swing b' to Locus of a' and project vertically to Locus of b (and vice versa) to expose True Length rays & exact true angles theta and phi.",
                "6. Extend FV to meet XY at h' -> project to TV line for HT; extend TV to meet XY at v -> project to FV line for VT.",
            ],
            formulas=[
                "Forward: dz = TL*sin(theta), dy = TL*sin(phi), dx = sqrt(TL^2 - dy^2 - dz^2), FV = sqrt(dx^2 + dz^2), TV = sqrt(dx^2 + dy^2)",
                "Inverse (alpha, beta, TL): dx = TL / sqrt(1 + tan^2(alpha) + tan^2(beta)), FV = dx / cos(alpha), TV = dx / cos(beta)",
                "True Angles from Components: theta = arcsin(dz / TL), phi = arcsin(dy / TL)",
                "Trace Collinearity: (z_A - z_VT) / (x_A - x_v) = (z_B - z_A) / dx; (y_A - y_HT) / (x_A - x_h) = (y_B - y_A) / dx",
                "FV + phi to VP: dy = FV * tan(phi), TL = FV / cos(phi)",
            ],
            geometrical_relationships=[
                "HT and a', b' / a, b are strictly collinear along the TV line and its XY projector from h'.",
                "VT, v (on XY), and FV line a'b' lie collinear; h' and HT share one vertical projector, v and VT share one vertical projector.",
            ],
            worked_examples=[
                {"problem": "Line inclined to both planes (rotating line & trace determination)", "page": 119, "notes": "Pages 118-127 cover worked problems for projections, apparent angles, midpoints, and HT/VT."},
                {"problem": "Line FV=60 mm at 45 deg, TL=100 mm, A in VP & 25 mm above HP", "page": 370, "notes": "Model Paper 5 Q3(a): dx = 60*cos(45), dy = sqrt(100^2 - 60^2) = 80 mm."},
                {"problem": "Line FV=65 mm at 15 deg, A in HP, VT 15 mm below HP, phi=30 deg", "page": 374, "notes": "Model Paper 9 Q3: TL = 65/cos(30) = 75.06 mm; solve collinearity for HT."},
            ],
            diagram_inspection_notes=[
                "Pages 117-126 Figs. 5.21-5.34: Keep a', b' above/below XY distinctly aligned vertically on thin 2H projectors; label HT/VT clearly with h' and v on XY.",
                "Never overlap angle text (alpha, beta, theta, phi) with TL dimensions.",
            ],
            common_mistakes=[
                "Confusing apparent angles (alpha/beta made by FV/TV with XY) with true inclinations (theta/phi to HP/VP).",
                "Using an arbitrary default like y_A = 20 mm when VT height already uniquely fixes y_A via collinearity (or failing to report a contradiction when an explicit y_A conflicts with VT).",
                "Allowing theta + phi > 90 deg.",
            ],
            verification_methods=[
                "Verify sqrt(dx^2 + dy^2 + dz^2) == TL within 0.05 mm.",
                "Verify FV a'b' and TV ab have equal horizontal projection x(b') - x(a') == x(b) - x(a) == dx.",
                "Verify VT (y=0) lies collinear with FV extension and HT (z=0) lies collinear with TV extension.",
            ],
            interpretation_patterns=[
                "straight line, true length, front view makes angle, top view makes angle, inclined to hp, inclined to vp, ht, vt, horizontal trace, vertical trace, quadrant.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf1_planes",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapter 5: Projection of Planes / Laminae (pp. 130–139)",
            topic="planes",
            subtopic="Regular Polygons, Circles, Rectangular & Semi-Circular Laminae Inclined to HP & VP",
            page_numbers=[130, 131, 132, 133, 134, 135, 136, 137, 138, 139],
            concepts_definitions=(
                "A plane figure (lamina) has negligible thickness. When parallel to a plane, its projection shows True Shape; when perpendicular to a plane, its projection is a straight line; when inclined to both, apply a three-stage Change-of-Position method."
            ),
            construction_principles=(
                "Stage 1: Place lamina parallel to HP (if resting on HP edge/corner) so TV shows True Shape and FV is a horizontal line on XY. "
                "Stage 2: Tilt Stage-1 FV line to angle theta to HP keeping resting edge/corner on XY, and project downward to get foreshortened Stage-2 TV. "
                "Stage 3: Re-orient Stage-2 TV edge/diagonal/diameter to phi_vp_deg (or beta apparent angle when true inclination phi is modified by foreshortening) and project up to intersect Stage-2 FV horizontal loci for final Stage-3 FV."
            ),
            methods=[
                {"name": "Change-of-Position 3-Stage Method", "rule": "1) True shape in HP + line on XY -> 2) Tilt line by theta to HP -> 3) Rotate TV to phi to VP and project up to horizontal loci from Stage 2 FV."},
                {"name": "Auxiliary Plane Method", "rule": "Keep Stage-2 TV fixed and draw auxiliary ground line X1Y1 inclined at beta/phi to view alternate projection."},
            ],
            step_by_step_procedures=[
                "1. Determine resting condition (on edge vs on corner; keep resting edge perpendicular to XY in Stage 1 TV so it turns cleanly into Stage 2 corner/edge line).",
                "2. Construct Stage 1 True Shape in TV and line projection on XY in FV.",
                "3. Replicate Stage 1 FV length inclined at theta to HP -> drop vertical projectors to horizontal loci from Stage 1 TV -> join Stage 2 TV.",
                "4. Replicate Stage 2 TV oriented at phi to VP -> project upward to meet horizontal loci from Stage 2 FV -> join Stage 3 Final Front View.",
            ],
            formulas=[
                "Foreshortened span perpendicular to resting edge in TV = true_span * cos(theta)",
                "True shape area ratio: Projected Area = True Area * cos(inclination)",
            ],
            geometrical_relationships=[
                "Circular lamina inclined to HP projects as an ellipse whose major axis equals true diameter D and minor axis equals D*cos(theta).",
            ],
            worked_examples=[
                {"problem": "Pentagonal/Hexagonal/Circular plane inclined to HP & VP", "page": 134, "notes": "Pages 131-138 Figs. 5.39-5.48 detail triangular, square, pentagonal, hexagonal, and circular laminae."},
            ],
            diagram_inspection_notes=[
                "Pages 132-138: Distinguish resting on corner vs resting on edge (edge perpendicular to XY -> corner stays on XY cleanly during tilt).",
            ],
            common_mistakes=[
                "Placing a resting edge parallel to XY in Stage 1 instead of perpendicular to XY before tilting to HP.",
                "Changing true edge dimensions during Stage 3 rigid rotation of TV.",
            ],
            verification_methods=[
                "Verify lengths parallel to resting edge remain strictly equal in Stage 1 TV and Stage 2 TV.",
            ],
            interpretation_patterns=[
                "lamina, plane, plate, pentagon, hexagon, triangle, square, circular lamina, inclined to hp, inclined to vp.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf1_solids",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapter 6: Projection of Solids (pp. 140–189)",
            topic="solids",
            subtopic="Prisms, Pyramids, Cylinder, Cone, Tetrahedron, Octahedron (Base/Edge/Face/Generator Inclinations)",
            page_numbers=list(range(140, 190)),
            concepts_definitions=(
                "Solids comprise Polyhedra (prisms, pyramids, regular tetrahedron/cube/octahedron bounded by flat faces) and Solids of Revolution (cylinder, cone, sphere). "
                "When the axis is inclined to HP & VP, project cleanly in three orthographic stages."
            ),
            construction_principles=(
                "Stage 1: Place solid with axis perpendicular to HP (base in/on HP) -> TV shows True Base shape, FV shows axial upright profile. "
                "Stage 2: Tilt Stage-1 FV so axis makes theta = axis_hp_deg with HP (or resting on edge/triangular face/rectangular face/generator as specified -> note for cone on generator, base radius R and height H force axis_hp_deg = arctan(R/H)!), projecting down for Stage-2 TV. "
                "Stage 3: Orient Stage-2 TV axis to axis_vp_deg (or beta) and project up to Stage-2 FV loci for final Stage-3 FV."
            ),
            methods=[
                {"name": "3-Stage Axis Inclination (Change of Position)", "rule": "Simple Upright -> Tilt to HP (Stage 2) -> Tilt to VP (Stage 3) keeping visible outer boundary solid and rear obscured edges dashed."},
                {"name": "Cone / Pyramid Resting on Generator or Slant Face", "rule": "When resting on HP on a generator (cone) or slant triangular face (pyramid), do NOT arbitrarily set axis=90; lay the generator/face horizontal along XY so axis inclination = atan(r/h)."},
            ],
            step_by_step_procedures=[
                "1. Draw Stage 1 TV (true base polygon/circle) with proper edge/corner orientation perpendicular to XY when resting on edge/face.",
                "2. Project Stage 1 FV with full axis height H (centerline dash-dot).",
                "3. Tilt Stage 1 FV cleanly around resting corner/edge on XY by angle specified (axis_hp_deg, or generator/face horizontal).",
                "4. Drop vertical projectors from tilted Stage 2 FV vertices to meet horizontal loci from Stage 1 TV -> determine visible vs hidden (dashed) edges from top view observer.",
                "5. Re-orient Stage 2 TV by axis_vp_deg and project upward to Stage 2 FV horizontal loci for Stage 3 Final Front View.",
            ],
            formulas=[
                "Cone slant generator length L = sqrt(R^2 + H^2); semi-apex angle = atan(R / H)",
                "Cone resting on generator axis inclination to HP = atan(R / H)",
                "Apparent axis inclination beta when true axis inclination is phi and FV elevation L_p: sin(beta) = (H*sin(phi)) / (H*cos(theta))",
            ],
            geometrical_relationships=[
                "Outermost contour polygon edges of any solid view are ALWAYS visible (solid); edges connecting the furthest vertex toward the plane behind the object are hidden (dashed).",
            ],
            worked_examples=[
                {"problem": "Cone/Cylinder/Prism/Pyramid resting on base corner, edge, face, or generator", "page": 152, "notes": "Pages 148-172 Figs. 6.10-6.52 illustrate all standard polyhedra & revolution solid rotations."},
                {"problem": "Orthographic exercise blocks with numbered faces", "page": 174, "notes": "Visual inspection of pp. 174-175 Fig. 6.53-6.58 shows multi-stepped blocks for projection practice."},
            ],
            diagram_inspection_notes=[
                "Pages 144-171: Outlines use crisp continuous lines, rear invisible base edges use short uniform dashes, axes use dash-dot centerlines.",
                "Note textbook print typos noted in visual audit: p. 149 Fig. 6.12 caption repeats Fig. 6.14; p. 171 ref prints 'Fig. 5.49' instead of '6.49'.",
            ],
            common_mistakes=[
                "Leaving resting generator/face vertical (axis_hp=90) when problem says 'resting on HP on one of its generators / rectangular face'.",
                "Drawing hidden rear base edges solid instead of dashed, or skipping Stage 1 + Stage 2 intermediate projections.",
            ],
            verification_methods=[
                "Verify 3D mesh edges and 2D projected vertices correspond under identical Euler/matrix transform (zero shifted outlines).",
                "Verify hidden edges lie behind visible front boundary relative to view normal.",
            ],
            interpretation_patterns=[
                "prism, pyramid, cylinder, cone, cube, cuboid, tetrahedron, octahedron, sphere, generator, rectangular face, triangular face, base edge, axis inclined.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf1_sections",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapter 12: Sections of Solids (pp. 269–281)",
            topic="sections",
            subtopic="AIP/AVP Cutting Planes, Apparent Sectional View (45-deg Hatching), True Shape of Section",
            page_numbers=list(range(269, 282)),
            concepts_definitions=(
                "Cutting an object with an imaginary Auxiliary Section Plane reveals internal details. "
                "The trace of an Auxiliary Inclined Plane (AIP, perpendicular to VP and inclined to HP) appears as the cutting line V.T. in Front View (chain line thick at ends). "
                "Cut surface is hatched with thin parallel section lines at 45 deg to XY (spaced ~2-3 mm)."
            ),
            construction_principles=(
                "1) Draw upright Views (FV & TV) -> 2) Draw Cutting Plane trace V.T. at section_angle_hp_deg & height z -> 3) Label cut points 1', 2'.. on solid edges/generators -> 4) Project vertically onto matching edges 1, 2.. in TV and apply 45-deg hatching -> 5) Draw auxiliary line X1Y1 parallel to V.T. and transfer TV depths (distances from XY) perpendicularly from X1Y1 to construct Exact True Shape of Section."
            ),
            methods=[
                {"name": "AIP Section & Parallel X1Y1 True Shape Projection", "rule": "Intersect V.T. with every slant edge / generator; transfer true depth y_k from TV to auxiliary perpendiculars off X1Y1 || V.T."},
            ],
            step_by_step_procedures=[
                "1. Draw FV & TV of complete uncut solid with axis dash-dot centerline.",
                "2. Mark section plane trace V.T. (thick ends, thin chain middle) at exact height and angle to HP.",
                "3. Locate intersection points 1', 2'... where V.T. cuts solid edges (note curved cones/cylinders also intersect equidistant generators).",
                "4. Project 1', 2'... down onto respective edges in TV, join cut polygon, and hatch at 45 deg.",
                "5. Erect X1Y1 parallel to V.T.; carry perpendicular projectors from 1', 2'... across X1Y1 by exact TV y-distances to draw & hatch True Shape.",
            ],
            formulas=[
                "Cutting line height at edge x: z(x) = z_center + (x - x_center) * tan(section_angle_hp_deg)",
                "Circular cone horizontal/oblique section true shapes: Circle (0 deg), Ellipse (< base angle), Parabola (= generator angle), Hyperbola (> generator angle)",
            ],
            geometrical_relationships=[
                "Width across True Shape perpendicular to projector direction equals exact TV depth across cut points.",
            ],
            worked_examples=[
                {"problem": "Section of prisms, pyramids, cylinder, cone & sphere with True Shape", "page": 274, "notes": "Pages 271-280 Figs. 12.2-12.16 cover AIP & AVP cuts with 45-deg hatching and X1Y1 True Shape."},
            ],
            diagram_inspection_notes=[
                "Pages 271-280: Retained lower solid outline is drawn heavy/bold while removed upper portion above V.T. remains thin construction.",
            ],
            common_mistakes=[
                "Rotating cut depths horizontally instead of projecting perpendicular to X1Y1 parallel to V.T.",
                "Omitting hatching lines or cutting axis without hatching full closed section loop.",
            ],
            verification_methods=[
                "Check True Shape boundary lies strictly planar along section plane normal and retains exact TV y-coordinates.",
            ],
            interpretation_patterns=[
                "section, sectional, cutting plane, truncated, true shape, aip, avp, hatched, vt cut.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf1_development",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapter 7: Development of Surfaces (pp. 190–210)",
            topic="development",
            subtopic="Parallel-Line Method (Prisms/Cylinders), Radial-Line Method (Pyramids/Cones), Triangulation",
            page_numbers=list(range(190, 211)),
            concepts_definitions=(
                "Surface development unfolds all lateral faces of a 3D solid onto a single flat plane with True Lengths preserved everywhere."
            ),
            construction_principles=(
                "Prisms & Cylinders use Parallel-Line Development (stretch-out width = perimeter n*s or pi*D). "
                "Pyramids & Cones use Radial-Line Development with radius = TRUE SLANT LENGTH L_true (NEVER foreshortened FV edge unless front edge/generator is parallel to VP!), "
                "and cone sector angle theta = (R / L_slant) * 360 deg."
            ),
            methods=[
                {"name": "Parallel-Line Development (Prisms & Cylinders)", "rule": "Stretch-out base length = perimeter; erect vertical edge projectors at true face spacing; transfer true cut heights horizontally from FV."},
                {"name": "Radial-Line Development (Pyramids & Cones)", "rule": "Find true slant edge O-A from FV by rotating a corner horizontal in TV; swing arc radius L_true; step chord width s (or sector theta = (R/L)*360) for N sectors; transfer true cut radii along each slant ray."},
            ],
            step_by_step_procedures=[
                "1. Draw orthographic FV and TV showing cut/hole features if truncated.",
                "2. Determine True Slant Length (for pyramids/cones) or full base perimeter (pi*D / n*s for cylinders/prisms).",
                "3. Unfold base boundary along horizontal stretch-out (prisms/cylinders) or circular arc centered at apex O (pyramids/cones).",
                "4. Mark true seam/generator stations and transfer cut edge true distances (never foreshortened heights) onto corresponding rays.",
                "5. Join developed vertices with straight lines (polyhedra) or smooth curve (cylinder/cone) and keep fold lines thin.",
            ],
            formulas=[
                "Cone slant height: L = sqrt(R^2 + H^2)",
                "Cone development sector angle: theta = (R / L) * 360 deg",
                "Cylinder stretch-out circumference: C = pi * D = 2 * pi * R",
                "Square pyramid true slant edge (side a, height H): L = sqrt((a / sqrt(2))^2 + H^2)",
            ],
            geometrical_relationships=[
                "Every edge drawn on a developed surface MUST equal its True Length in 3D space.",
            ],
            worked_examples=[
                {"problem": "Development of cylinder, prism, cone, pyramid & frustum/cut solids", "page": 195, "notes": "Pages 191-208 Figs. 7.1-7.24 show parallel-line, radial-line, and hole cutout developments."},
            ],
            diagram_inspection_notes=[
                "Pages 191-206: Show original upright orthographic FV adjacent to stretched-out development aligned horizontally with stretch-out edges.",
            ],
            common_mistakes=[
                "Using apparent/foreshortened slant height of a rotated pyramid edge instead of True Slant Length L = sqrt(r_circ^2 + H^2).",
                "Using wrong sector formula (L/R)*360 instead of (R/L)*360.",
            ],
            verification_methods=[
                "Check cone sector angle == (R/L)*360 deg and stretch-out width == perimeter.",
            ],
            interpretation_patterns=[
                "development, lateral surface, stretch out, sector angle, radial line, parallel line, frustum development, unfolded.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf1_isometric_orthographic",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapters 9 & 11: Isometric Projection & Orthographic Conversions (pp. 216–237, 261–268; Worksheets pp. 314–347)",
            topic="isometric_orthographic",
            subtopic="Isometric Scale (sqrt(2/3)), Isometric View vs Projection, Four-Centre Ellipse, Orthographic Conversion",
            page_numbers=list(range(216, 238)) + list(range(261, 269)) + list(range(314, 348)),
            concepts_definitions=(
                "Isometric Projection foreshortens all three principal axes (drawn vertical & at +-30 deg to horizontal) uniformly by ratio sqrt(2/3) = 0.8165 (approx 0.82) relative to true length. "
                "Isometric View / Drawing plots TRUE dimensions directly along those 30 deg / 90 deg axes (approx 22.5% larger than isometric projection). "
                "Non-isometric lines & inclined chamfers CANNOT be measured by direct length — locate endpoints via Box/Offset coordinates first, then join."
            ),
            construction_principles=(
                "Use Four-Centre Approximation Method to draw isometric circles/arcs inside a rhombus of side D (or 0.8165*D for Isometric Projection): join obtuse corners to opposite midpoints to locate minor centers 1, 3 and obtuse corners M, N for four smooth arcs."
            ),
            methods=[
                {"name": "Isometric Scale Construction", "rule": "Draw 45-deg true-length line and 30-deg isometric-length line from O; drop vertical projectors from 10mm..N marks on 45-deg ray down to 30-deg ray."},
                {"name": "Box Method for Solids & Non-Isometric Features", "rule": "Enclose object/pyramid/cone in isometric rectangular prism L x W x H; transfer vertex offsets from box corners."},
                {"name": "Four-Centre Ellipse", "rule": "Inside isometric square rhombus A-B-C-D, join obtuse vertices B & D to opposite midpoints -> strike large-radius arcs from B, D and small-radius arcs from intersection centers."},
                {"name": "First-Angle Orthographic Conversion", "rule": "Front View above XY, Top View aligned directly below XY, Left-Side View projected to Right of FV via 45-deg miter line from XY + TV."},
            ],
            step_by_step_procedures=[
                "1. Determine whether question asks 'Isometric View' (true lengths) or 'Isometric Projection' (apply 0.8165 factor!).",
                "2. Establish horizontal datum and draw 30 deg left, 30 deg right, and 90 deg vertical isometric axes.",
                "3. Construct enclosing isometric bounding box (L x W x H).",
                "4. Cut stepped pockets, inclined slots, and Four-Centre ellipses via coordinate offsets along isometric axes.",
                "5. Darken final visible edges bold (HB); omit hidden lines in final isometric presentation unless explicitly requested.",
            ],
            formulas=[
                "Isometric scale ratio = cos(45 deg) / cos(30 deg) = sqrt(2/3) = 0.81649658 (~0.82)",
                "True axis spacing = 120 deg apart (30 deg above horizontal left/right + 90 deg vertical)",
            ],
            geometrical_relationships=[
                "Front View width == Top View width; Front View height == Side View height; Top View depth == Side View width (45 deg miter reflection).",
            ],
            worked_examples=[
                {"problem": "Isometric scale & 4-centre ellipse for cylinders/cones/frustums/machine blocks", "page": 220, "notes": "Pages 217-237 & 261-268 cover sphere isometric (always uses TRUE radius, never 0.82*r, wait sphere diameter scales in true size as sphere center uses isometric dist!) and machine brackets."},
                {"problem": "Worksheets Figs. 1-96 (isometric <-> orthographic grid plates)", "page": 316, "notes": "Pages 316-347 inspected visually: Figs. 1-75 isometric-to-orthographic, Figs. 76-96 orthographic-to-isometric including numbered face matching."},
            ],
            diagram_inspection_notes=[
                "Pages 316-347 Worksheets: Visual inspection shows pure scanned grid problems with arrows marking Front View direction; pages 348-355 are blank practice grid templates.",
                "Page 237 Fig. 9.36 House (82 chars OCR): visually confirmed dimensions 600 x 600 x 400 x 525.",
            ],
            common_mistakes=[
                "Using true lengths when 'Isometric Projection' is specified, OR scaling by 0.8165 when 'Isometric View' is requested.",
                "Drawing slanted/chamfered edges at arbitrary angles instead of plotting endpoints on isometric grid axes.",
                "Confusing LSV placement: in First-Angle Projection, looking from LEFT draws Side View on RIGHT of Front View.",
            ],
            verification_methods=[
                "Verify Sphere visible outline in Isometric Projection uses TRUE radius R while height center offset along vertical axis uses 0.8165*z.",
                "Verify orthographic FV/TV/SV alignments strictly share horizontal/vertical projectors & 45-deg miter transfer.",
            ],
            interpretation_patterns=[
                "isometric view, isometric projection, isometric scale, orthographic views, convert isometric, l-bracket, stepped block, four centre, miter line.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf1_oblique_auxiliary_intersections",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapters 8 & 10: Intersection of Surfaces & Oblique / Perspective Projections (pp. 211–215, 238–260)",
            topic="oblique_auxiliary",
            subtopic="Cavalier & Cabinet Oblique, 1/2/3-Point Perspective (Visual Ray & Vanishing Point), Solid Intersections",
            page_numbers=list(range(211, 216)) + list(range(238, 261)),
            concepts_definitions=(
                "Oblique Projection keeps the front face parallel to PP (true shape/scale) while receding edges project at angle alpha (30/45/60 deg): Cavalier uses full 1:1 depth scale; Cabinet uses 1:2 (half) receding depth scale. "
                "Perspective Projection uses converging visual rays from Station Point (S) through Picture Plane (PP) onto Horizontal/Ground Lines (HL/GL)."
            ),
            construction_principles=(
                "Visual Ray Method projects rays from Top View corners to s (TV) and Front View corners to s' (FV); intersections at PP in TV drop vertically to intersect s'-FV rays. "
                "Intersections of Solids locate piercing points along common cutting planes passing parallel to axes."
            ),
            methods=[
                {"name": "Cavalier & Cabinet Oblique", "rule": "Front face orthogonal 1:1; receding depth axis at 45 deg with ratio 1.0 (Cavalier) or 0.5 (Cabinet)."},
                {"name": "Perspective Visual Ray & Vanishing Point Method", "rule": "Locate PP edge, Ground Line GL, Horizon Line HL (eye height), Station Point s/s'; draw receding lines toward VP_L / VP_R or intersect PP visual rays."},
                {"name": "Curve of Intersection (Cutting-Plane Method)", "rule": "Pass horizontal/vertical cutting planes cutting both solids along straight elements or circles; mark common points in FV & TV."},
            ],
            step_by_step_procedures=[
                "1. Draw PP (Top View datum) and GL + HL (Front View elevations).",
                "2. Place object plan at stated distance/angle behind PP and locate Station Point S in TV and FV.",
                "3. Join corner visual rays to s (piercing PP) and s'; drop verticals from PP intersections onto corresponding s' elevation rays.",
            ],
            formulas=[
                "Cavalier depth scale = 1.0; Cabinet depth scale = 0.5",
                "Perspective Vanishing Point: draw line from Station Point s parallel to object edge -> meets PP at v -> project vertically to HL for VPL/VPR",
            ],
            geometrical_relationships=[
                "Lines parallel to PP remain undistorted in true direction in perspective without vanishing.",
            ],
            worked_examples=[
                {"problem": "Vertical cylinder penetrated by horizontal cylinder", "page": 212, "notes": "Chapter 8 Figs. 8.1-8.5 show keyway & curved saddle intersection construction."},
                {"problem": "1-Point & 2-Point Perspective of Prisms & Pyramids", "page": 248, "notes": "Chapter 10 Figs. 10.10-10.22 illustrate Visual Ray and Vanishing Point constructions."},
            ],
            diagram_inspection_notes=[
                "Pages 244-258: Keep Station Point projectors thin (2H) and clearly distinguish PP, HL, GL.",
            ],
            common_mistakes=[
                "Forgetting 0.5 depth foreshortening in Cabinet oblique projection.",
                "Drawing parallel perspective lines when edges are inclined to PP instead of converging to Vanishing Points on HL.",
            ],
            verification_methods=[
                "Verify every vanishing point lies strictly on the Horizon Line (HL).",
            ],
            interpretation_patterns=[
                "cavalier, cabinet, oblique projection, perspective, picture plane, station point, ground plane, vanishing point, horizon line, auxiliary view, intersection, penetration.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf1_standards_conventions",
            pdf_number=1,
            source_pdf=PDF1_SOURCE_LABEL,
            chapter="Chapters 1–2, 13–14 & Annexure: Instruments, Lines (BIS SP 46), Lettering, Dimensioning, Hatching Conventions (pp. 12–41, 282–313, 356)",
            topic="intro",
            subtopic="BIS Conventions, Sheet Sizes, Title Block, Line Weights, Arrowheads, Dimensioning Rules & Basic Constructions",
            page_numbers=list(range(12, 42)) + list(range(54, 70)) + [356],
            concepts_definitions=(
                "Standard BIS SP 46:2003 drawing sheets maintain width:length = 1:sqrt(2) (A0=841x1189 .. A4=210x297). "
                "Line Hierarchy & Precedence: Type A continuous thick (HB/H visible outlines) > Type G dashed medium (hidden) > Type K/G cutting plane > Type H/B chain thin centerlines (2H construction/dimension/extension)."
            ),
            construction_principles=(
                "BIS Arrowhead length:depth ratio = 3:1 (filled closed); dimension text centered cleanly ABOVE line (Aligned) or upright centered (Unidirectional); "
                "never cross extension lines across dimension lines; use PHI before diameter, R before radius; replace obsolete terms 'Elevation/Plan' with 'Front View / Top View'."
            ),
            methods=[
                {"name": "Basic Geometrical Constructions (Ch. 4 pp. 54–69)", "rule": "Perpendicular bisection, angle bisection, parallel line division, regular polygon by semicircle/4-6 perpendicular bisector/general protractor method, internal/external tangents."},
            ],
            step_by_step_procedures=[
                "1. Lay out thin 2H construction/division/bisector arcs cleanly.",
                "2. Maintain >= 2:1 contrast ratio between thick visible object lines (HB) and thin 2H construction/dimension lines.",
                "3. Keep small 1–2 mm gap before extension lines and extend ~2–3 mm past arrowhead.",
            ],
            formulas=[
                "Sheet aspect ratio X:Y = 1 : sqrt(2); A0 area = 1 m^2 (841 x 1189 mm)",
                "Exterior/central angle of regular n-gon = 360 / n deg; interior angle = (n - 2) * 180 / n deg",
                "Arrowhead proportion length : depth = 3 : 1",
            ],
            geometrical_relationships=[
                "Centerlines intersect ONLY at long dashes, never at short dashes or gaps.",
            ],
            worked_examples=[
                {"problem": "BIS Dimensioning violations vs correct placements", "page": 37, "notes": "Fig. 2.36 visually contrasts 16 standard errors including 'PHI 54' vs '54 PHI' and leader arrows."},
            ],
            diagram_inspection_notes=[
                "Page 23 Table 2.3: Line priority Visible > Hidden > Cutting > Centerline.",
                "Page 356 Annexure: Material section hatching symbols (metals 45 deg solid, glass broken slant, concrete stippled triangles, wood grain).",
            ],
            common_mistakes=[
                "Placing centerlines crossing at small gaps or using extension lines directly attached without gap.",
                "Using 'Elevation'/'Plan' instead of modern BIS 'Front View' / 'Top View'.",
            ],
            verification_methods=[
                "Check all labels match BIS standards and line weights clearly separate visible outlines from thin 2H construction lines.",
            ],
            interpretation_patterns=[
                "bisect, divide line, divide circle, polygon, tangent, internal tangent, triangle, circle through 3 points, inscribed circle, bis sp 46, arrowhead, dimensioning, line precedence.",
            ],
        ),
    ]
