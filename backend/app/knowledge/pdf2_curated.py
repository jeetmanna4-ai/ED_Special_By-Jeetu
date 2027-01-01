"""
Verified structured Engineering Drawing knowledge distilled from ALL 369 pages of:
  PDF 2: Engineering Drawing (Plane and Solid Geometry), 50th Revised Ed. — Part 1 (pp. 1-369)
         N. D. Bhatt (Revised by V. M. Panchal & Pramod R. Ingle, Charotar Publishing House).
Adds N. D. Bhatt-specific methods, auxiliary-plane procedures, loci/mechanisms (Ch. 7),
evolutes/trochoids/helical springs/cams (Ch. 6), advanced oblique line & trace theorems (Ch. 10),
plane traces (Ch. 12), spheres in contact (Ch. 13), sectioning rules (Ch. 14), and geodesic
development start (Ch. 15), integrating alongside PDF 1 without overwriting PDF 1.
"""

from typing import List
from .schemas import KnowledgeTopicEntry

PDF2_SOURCE_LABEL = "PDF 2 — Engineering Drawing, 50th Ed. Part 1 (N. D. Bhatt, V. M. Panchal, P. R. Ingle)"


def get_pdf2_curated_entries() -> List[KnowledgeTopicEntry]:
    return [
        KnowledgeTopicEntry(
            entry_id="pdf2_scales",
            pdf_number=2,
            source_pdf=PDF2_SOURCE_LABEL,
            chapter="Chapter 4: Scales (pp. 65–82; book pp. 51–68)",
            topic="scales",
            subtopic="Plain, Diagonal, Vernier (Forward/Backward/Circular), Shrunk Scale, Comparative & Scale of Chords",
            page_numbers=list(range(65, 83)),
            concepts_definitions=(
                "N. D. Bhatt defines R.F. identically to PDF 1, and adds Shrunk Scale (actual measurement distorted by map shrinkage: "
                "Shrunk R.F. = Shrinkage Factor * Original R.F.), Time/Speed Comparative Scales (same R.F., different units such as km & min), "
                "and Circular Vernier Scales for angular instruments (theodolite / surveying dials dividing degrees into arc-minutes)."
            ),
            construction_principles=(
                "In addition to PDF 1 linear scale layout: for Backward (Retrograde) Vernier, N divisions on Vernier equal (N+1) main scale divisions "
                "(Least Count = 1 VSD - 1 MSD), reading opposite to main scale direction; for Shrunk Scale, first determine Shrinkage Factor = Shrunk Length / Actual Length, "
                "then Corrected R.F. = Shrinkage Factor * Original R.F."
            ),
            methods=[
                {"name": "N. D. Bhatt Backward / Retrograde Vernier", "rule": "Take (N+1) MSD leftward/beyond 0 and divide into N VSD; 1 VSD = ((N+1)/N) MSD; mark distance V*VSD left + M*MSD right."},
                {"name": "Shrunk / Shrinkage Factor Scale", "rule": "Shrinkage Factor = (measured length on shrunk map) / (true original length); R.F._shrunk = Shrinkage Factor * R.F._original."},
                {"name": "Circular Arc Vernier", "rule": "Concentric circular tracks for main scale (e.g., 0.5 deg MSD) and circular vernier ((N-1) or (N+1) arc segments divided into N VSD for 1 arc-min LC)."},
                {"name": "Scale of Chords (Bhatt 4-6)", "rule": "Draw base AO (=R), erect perpendicular AB (=R) at A, swing quarter circle BO centered at A; strike chord arcs from B onto line AB extended for 10..90 deg."},
            ],
            step_by_step_procedures=[
                "1. When a map has shrunk (e.g., 25 cm line shrunk to 24 cm), compute Shrinkage Factor SF = 24/25 = 0.96 BEFORE computing Length of Scale.",
                "2. For Backward Vernier readings (e.g., Problem 4-24, p. 77), decompose target reading into k * (1 VSD) + m * (1 MSD) so last digits align.",
                "3. Keep '0' between secondary subdivisions (left) and primary divisions (right) just as in PDF 1.",
            ],
            formulas=[
                "Shrinkage Factor = Shrunk Length / Original True Length; Shrunk R.F. = SF * Original R.F.",
                "True Area = Measured Shrunk Area / (SF^2)",
                "Circular Vernier LC = (1 MSD) / N (deg or arc-min)",
                "Scale of Chords chord length c(theta) = 2 * R * sin(theta / 2), zero-based at origin O with R = AB",
            ],
            worked_examples=[
                {"problem": "Shrunk scale: 1 cm = 2.5 m map shrunk so 10 cm reads 9.5 cm (p. 82 Problem 28)", "page": 82, "notes": "SF = 0.95 -> Corrected R.F. = 0.95 / 250 = 1 / 263.16."},
                {"problem": "Circular vernier reading 0.5 deg MSD to 1 min precision (Prob 4-25)", "page": 78, "notes": "Fig. 4-22: 29 MSD divided into 30 VSD -> LC = 1 arc-minute."},
            ],
            diagram_inspection_notes=[
                "Pages 67-80 Figs. 4-1..4-24: Bhatt extends scale sub-divisions left from 0 and uses clear angled ray subdivisions downward from A.",
            ],
            common_mistakes=[
                "Applying linear SF instead of SF^2 when correcting shrunk map areas.",
                "Confusing Scale of Chords center (vertex A) vs 0-degree end (top endpoint B along quarter arc).",
            ],
            verification_methods=[
                "Check Shrunk Length = SF * Original True Length and check Vernier sum k*VSD + m*MSD == Target Reading.",
            ],
            interpretation_patterns=[
                "shrunk scale, shrinkage factor, circular vernier, backward vernier, speed scale, time scale, scale of chords.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf2_curves_evolutes_cams",
            pdf_number=2,
            source_pdf=PDF2_SOURCE_LABEL,
            chapter="Chapter 6: Curves Used in Engineering Practice — Conics, Evolutes, Trochoids, Helices & Cams (pp. 115–164; book pp. 101–150)",
            topic="conics",
            subtopic="Conics, Loop-of-Thread Ellipse, Triangle Construction, Normal/Tangent Methods, Evolutes & Centres of Curvature",
            page_numbers=list(range(115, 131)) + list(range(144, 148)),
            concepts_definitions=(
                "Extends conic geometry with Conjugate Diameters (OB/OP, Fig. 6-8), Triangle Ellipse ABC (Problem 6-3, p. 121-122), "
                "Loop-of-Thread Mechanical Ellipse (PF1 + PF2 = AB), Parabola Axis Finder from any two parallel chords (Problem 6-9, p. 124), "
                "and Evolutes — the locus of the Centre of Curvature O_p across points of a conic, cycloid, epicycloid, hypocycloid, or involute."
            ),
            construction_principles=(
                "Tangent at any Conic point P (Focus-Directrix Method, Problem 6-16, p. 129): join P to Focus F, draw line from F perpendicular to PF meeting Directrix at T -> TP is the exact Tangent, perpendicular at P is Normal. "
                "Centre of Curvature at vertex V (Parabola: OF = VF; Ellipse Method II: draw rectangle AOCE of half-axes, join AC, perpendicular from E to AC cuts axes at O1, O2!)."
            ),
            methods=[
                {"name": "Bhatt Triangle Ellipse Construction (Prob 6-3, pp. 121-122)", "rule": "Construct triangle ABC, bisect AB at O, extend CO to D with CO=OD, complete conjugate parallelogram PQRS and subdivide symmetrically."},
                {"name": "Evolute & Vertex Curvature Centers O1, O2 (Prob 6-35 to 6-37, pp. 144-146)", "rule": "Draw Normal PN to axis, perpendicular NR at N to cut PF at R, perpendicular RO to PR at R -> O_p on normal is Centre of Curvature."},
                {"name": "Asymptotes & Directrix from Foci/Vertices (Hyperbola Prob 6-13/14, pp. 127-128)", "rule": "Auxiliary circle on FF1 diameter meets verticals at V, V1 in A -> OA are exact Asymptotes; circle of radius OV1 meets perpendicular R-S on CD (Directrix)."},
            ],
            formulas=[
                "Tangent-Focal Property (Conics): angle(T-F-P) = 90 deg where T is tangent intersection with Directrix",
                "Parabola vertex center of curvature: O on axis with VO = 2 * VF",
                "Ellipse Normal bisects angle F1-P-F2 internally; Hyperbola Tangent bisects angle F1-P-F2",
            ],
            worked_examples=[
                {"problem": "Ellipse through three vertices of triangle ABC (100, 80, 60 mm) & Tangent/Normal", "page": 121, "notes": "Fig. 6-10: conjugate axes transformation via midpoint O."},
                {"problem": "Evolute of Ellipse & Centre of Curvature (Method I & II)", "page": 145, "notes": "Fig. 6-53..6-57: vertex curvature centers plus intermediate cusp loop outside minor axis."},
            ],
            diagram_inspection_notes=[
                "Pages 117-129 Figs. 6-2..6-25: Tangent line TP always passes through right-angle projection F-T onto Directrix AB; Tangent Method Parabola (Fig. 6-19 p. 126) numbers 1..7 up OA and 1'..7' down OB identically to PDF 1.",
            ],
            common_mistakes=[
                "Assuming Evolute of an ellipse stays strictly inside the ellipse (Fig. 6-57 clearly shows O2 vertices extend outside the minor axis!).",
            ],
            verification_methods=[
                "Verify Normal at P bisects F1-P-F2 (ellipse) or satisfies slope perpendicularity with F-T (general conic).",
            ],
            interpretation_patterns=[
                "evolute, centre of curvature, conjugate axes, loop of thread, tangent normal to conic, hyperbola asymptotes.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf2_curves_trochoid_springs_cams",
            pdf_number=2,
            source_pdf=PDF2_SOURCE_LABEL,
            chapter="Chapter 6 (Art. 6-2 to 6-7): Trochoids, Epitrochoids, Hypotrochoids, Springs, Screw Threads & Cams (pp. 131–164; book pp. 117–150)",
            topic="curves",
            subtopic="Trochoid, Epitrochoid, Hypotrochoid, Helical Springs (Square/Circular Wire), Double-Threaded Screws, Conical Helix & Cams",
            page_numbers=list(range(131, 165)),
            concepts_definitions=(
                "Beyond Cycloid/Epi/Hypocycloid/Involutes/Spirals/Helix: Trochoids track a point rigidly attached at offset R_offset != r from center C inside (Inferior Trochoid) or outside (Superior Trochoid, looped!) the rolling circle. "
                "Epitrochoids and Hypotrochoids apply this rigid interior/exterior point offset to curved circular directing paths. "
                "Also defines Helical Springs via Spring Index = Mean Coil Diameter / Wire Diameter, Square/Double Screw Threads (Lead = 2 * Pitch), Conical Springs, and Cam follower profiles."
            ),
            construction_principles=(
                "For Inferior/Superior Trochoid, rolling period & base division STILL use generating circumference pi*D (or 2*r sector angle), NOT 2*pi*R_offset, because rolling contact occurs strictly at the rolling circle radius r! "
                "For Circular Wire Spring (Prob 6-52 p. 154), draw mean helix axis and sweep circles of diameter d_wire at 12 station centers; tangent envelope gives spring contour."
            ),
            methods=[
                {"name": "Inferior & Superior Trochoids / Epitrochoids / Hypotrochoids (6-2-2..6-2-5)", "rule": "Divide rolling circumference pi*D into 12 parts; swing radius R1 (<r) or R2 (>r) from C1..C12 onto offset horizontal/circular stations."},
                {"name": "Square & Circular Helical Spring Projection (6-6-2, pp. 153-154)", "rule": "Mean D = Spring Index * d_wire; Outside D = Mean D + d_wire, Inside D = Mean D - d_wire; step 12 pitch divisions axially."},
                {"name": "Conical Helix & Conical Spring (6-6-4, pp. 156-157)", "rule": "Radial projection linearly reduces radius r(theta) -> 0 toward apex O proportional to axial height z(theta)."},
                {"name": "Cam Profile Construction (Knife-Edge & Roller Follower, Art. 6-7 pp. 157-158)", "rule": "Plot base circle, pitch curve around roller center locus at uniform/SHM/UARM displacement stations, then draw inward envelope tangent to roller circles."},
            ],
            formulas=[
                "Cycloid parametric: x = a*(theta - sin(theta)), y = a*(1 - cos(theta))",
                "Epicycloid parametric: x = (a+b)*cos(theta) - a*cos(((a+b)/a)*theta)",
                "Astroid Hypocycloid (R = 4r): x = R*cos^3(theta), y = R*sin^3(theta)",
                "Spring Index = Mean Coil Diameter / Wire Diameter",
                "Logarithmic Spiral: r = a^theta; Tangent-Radius constant angle tan(alpha) = log10(e) / log10(a)",
                "Helix Angle: tan(theta) = Pitch / (pi * D)",
            ],
            worked_examples=[
                {"problem": "Double-threaded square screw outside dia 120 mm, pitch 45 mm (Prob 6-53)", "page": 155, "notes": "Lead = 2 * 45 = 90 mm; thread depth = 0.5 * pitch = 22.5 mm."},
                {"problem": "Helix on cone D=75, H=100, pitch=75 & development (Prob 6-54)", "page": 156, "notes": "Fig. 6-72 plots Archimedes-like spiral in Top View and unfolded geodesic spiral on sector development."},
            ],
            diagram_inspection_notes=[
                "Pages 133-138 Figs. 6-31..6-41: Superior trochoids form lower loops crossing base line whenever R_2 > r.",
                "Page 158 Fig. 6-74: Distinguishes Pitch Curve (cam profile for Knife-Edge) vs Working Surface (inner envelope tangent to Roller circles).",
            ],
            common_mistakes=[
                "Setting Trochoid rolling base distance to 2*pi*R_offset instead of the actual rolling circle circumference 2*pi*r.",
                "Treating Pitch == Lead on multi-start threads (for k-start screw, Lead = k * Pitch).",
            ],
            verification_methods=[
                "Verify rolling length == 2*pi*r regardless of tracing point eccentricity R_offset.",
            ],
            interpretation_patterns=[
                "trochoid, superior trochoid, inferior trochoid, epitrochoid, hypotrochoid, spring index, helical spring, double thread, screw thread, cam profile, roller follower, knife edge.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf2_mechanisms_loci",
            pdf_number=2,
            source_pdf=PDF2_SOURCE_LABEL,
            chapter="Chapter 7: Loci of Points — Simple Mechanisms (pp. 165–182; book pp. 151–168)",
            topic="mechanisms_gears",
            subtopic="Slider-Crank (Inline & Offset), Four-Bar Mechanism, Slotted Link, Trammel Ellipse & Limiting Positions",
            page_numbers=list(range(165, 183)),
            concepts_definitions=(
                "Plots coupler curves and output travel of kinematic linkages across one full crank revolution (12 equal 30 deg crank stations) using Compass-Arc kinematic inversion."
            ),
            construction_principles=(
                "Inline Slider-Crank: Stroke Length = 2 * Crank Radius OA. "
                "Offset Slider-Crank (guide line CD offset by e from crank center O): Limiting Extreme Positions B' and B'' occur at (Connecting Rod - Crank) = |AB - OA| and (AB + OA) centered at O (Fig. 7-11, pp. 168-169) -> Quick-Return Ratio != 1! "
                "Elliptical Trammel (Fig. 7-24, p. 178): any point on sliding bar PR at distances a, b from P & R traces an exact ellipse with semi-axes a and b (midpoint traces quarter-circle/ellipse)."
            ),
            methods=[
                {"name": "12-Station Slider-Crank & Coupler Curve Method", "rule": "Divide crank circle into 12 stations (1..12); from each station k strike radius = rod length AB onto slider guide to find Bk; mark tracer point P along A_k-B_k (or extension)."},
                {"name": "Four-Bar Linkage & Limiting Oscillation Envelope", "rule": "With driven pivot Q radius (QB+AB) and (AB-QB) locate dead-center limits A' and A''; step 12 stations across active arc."},
                {"name": "Shaping Machine Oscillating Slotted-Link", "rule": "Sweep fixed crank circle center O2 inside oscillating link O4-D; plot extreme tangent rays and uniform linear travel along guide."},
            ],
            formulas=[
                "Inline Slider-Crank Stroke Length = 2 * Crank Radius r",
                "Offset Slider-Crank Dead-Center Radii from Crank Pivot O: R_min = AB - OA, R_max = AB + OA",
                "Shaping Machine Quick-Return Angle Ratio -> Time Ratio = alpha / (360 - alpha)",
            ],
            worked_examples=[
                {"problem": "Offset slider-crank with OA=375, AB=1500, offset=225, P at 450 & Q at 300 past B", "page": 168, "notes": "Fig. 7-11 constructs exact dead-center B', B'' slider travel limits and figure-8 coupler curve."},
                {"problem": "Elliptical Trammel Mechanism (sliding guides 90 deg, Fig. 7-24)", "page": 177, "notes": "Pages 177-178 show quarter ellipse swept by midpoint S1..S14."},
            ],
            diagram_inspection_notes=[
                "Pages 168-179 Figs. 7-10..7-25: Include dead-center extreme positions explicitly in addition to the 12 uniform 30 deg crank angles so turnaround peaks are never clipped.",
            ],
            common_mistakes=[
                "Forgetting dead-center limiting positions B', B'' in offset/four-bar mechanisms, missing sharpest turns of the coupler curve.",
            ],
            verification_methods=[
                "Verify link distance ||A_k - B_k|| equals exact rod length AB at every station k = 1..12.",
            ],
            interpretation_patterns=[
                "slider crank, offset slider, four bar mechanism, connecting rod, crank, coupler curve, dead center, quick return, trammel mechanism, locus of point.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf2_points_lines_traces",
            pdf_number=2,
            source_pdf=PDF2_SOURCE_LABEL,
            chapter="Chapters 8–10: Orthographic Code, Points & Straight Lines (pp. 183–254; book pp. 169–240)",
            topic="lines",
            subtopic="BIS Code SP:46-2003, Point Shortest Distance from XY, Multi-Quadrant Lines, Midpoint & Trace-Projector Problems",
            page_numbers=list(range(183, 255)),
            concepts_definitions=(
                "Covers complete N. D. Bhatt Chapters 8-10: BIS SP:46-2003 First-Angle symbols (Table 8-1 p. 186), "
                "shortest distance of a point P from reference line XY = sqrt(h^2 + d^2) via side/AVP projection (Prob 9-3 p. 206), "
                "lines spanning across two quadrants (e.g., End A in 1st quadrant, End B in 3rd quadrant passing through HP & VP), "
                "distance between end projectors (d_proj = dx), distance between trace projectors (x_HT - x_VT), and Midpoint construction."
            ),
            construction_principles=(
                "Bhatt Trace Rule Summary (pp. 232-235): "
                "1) Extend FV a'b' to meet XY at h'; draw projector perpendicular to XY from h' to meet TV line ab (or extended) at H.T. "
                "2) Extend TV ab to meet XY at v; draw projector perpendicular to XY from v to meet FV line a'b' (or extended) at V.T. "
                "3) End Projector Distance rule: when distance between end projectors = D_ep is given alongside view heights/depths, horizontal span dx = D_ep, directly fixing view slope! "
                "4) Midpoint Theorem: midpoint projection m' bisects a'b' and m bisects ab linearly along identical vertical projector!"
            ),
            methods=[
                {"name": "N. D. Bhatt Two-View Rotating-Line & Trace Method (pp. 226-235)", "rule": "Establish loci of endpoints; connect a'b1' = TL at theta -> drop to Locus of a for PL -> swing to b; identically locate EL -> swing to b'; extend FV/TV to h' & v for HT/VT."},
                {"name": "Trapezoidal Method for Line Projections & Traces (p. 234-235)", "rule": "At a' & b' erect perpendiculars a'A1 = y_A and b'B1 = y_B (opposite sides if opposite quadrants!) -> line A1B1 gives TL, inclination phi, and intersects FV at V.T.!"},
                {"name": "Apparent Angles & Trace Reconstruction (Prob 10-28, p. 241)", "rule": "Use given FV angle alpha, TV angle beta, or end/trace projector spans to reconstruct exact TL = sqrt(dx^2 + dy^2 + dz^2), true inclinations, and traces."},
            ],
            step_by_step_procedures=[
                "1. Check quadrant of each endpoint A and B carefully (if signs differ between A and B, plot opposite sides of XY and line crosses XY between traces!).",
                "2. Check if apparent FV/TV angles (alpha, beta) or true angles (theta, phi) or End-Projector distance dx are given.",
                "3. Locate HT vertically from h' (FV intersect XY) onto TV line, and VT vertically from v (TV intersect XY) onto FV line.",
                "4. Cross-verify TL = sqrt(dx^2 + dy^2 + dz^2), FV = sqrt(dx^2 + dz^2), TV = sqrt(dx^2 + dy^2).",
            ],
            formulas=[
                "Point shortest distance from XY (Prob 9-3 p. 206): R_xy = sqrt(z_hp^2 + y_vp^2)",
                "Projector span: D_ep = |x_B - x_A| = dx",
                "Midpoint projection: x(m) = (x_A + x_B)/2, z(m') = (z_A + z_B)/2, y(m) = (y_A + y_B)/2",
                "Trapezoid TL check: A1B1 = TL, tan(theta) = (z_B - z_A)/dx, tan(phi) = (y_B - y_A)/dx",
            ],
            worked_examples=[
                {"problem": "End projectors 70 mm apart, HT & VT 110 mm apart, alpha=60, beta=30 (Prob 10-28)", "page": 241, "notes": "Fig. 10-53: TL=146 mm, theta=56 deg, phi=16 deg, VT=191 above XY, HT=64 below XY."},
                {"problem": "FV=60 mm at 60 deg to XY, A 15 above HP & 20 in front VP, phi=45 deg (Prob 10-39)", "page": 249, "notes": "Fig. 10-64: dx = 60*cos(60)=30, dy = 88*sin(45) -> solve TL & theta."},
                {"problem": "Midpoint M at 40 above HP, TL=85 mm inclined 30 to HP (Prob 10-42)", "page": 250, "notes": "Construct outward from midpoint m', m symmetrically along loci."},
            ],
            diagram_inspection_notes=[
                "Pages 198-202 Figs. 8-21..8-26 (p. 202 low-OCR visual plate): 30 machine-block orthographic multi-view exercises with BIS SP:46 layout.",
                "Pages 228-251 Figs. 10-36..10-67: Point views a', a use lowercase prime for FV and unprimed lowercase for TV; auxiliary views use a1', b1'.",
            ],
            common_mistakes=[
                "Drawing both ends on the same side of XY when one end lies in Q1 and the other in Q2/Q3/Q4 (Multi-Quadrant Trapezoid rule puts opposite-quadrant perpendiculars on opposite sides of FV/TV line!).",
                "Confusing distance between trace projectors with distance between end projectors.",
            ],
            verification_methods=[
                "Check all 4 collinearity invariants: x(a')=x(a), x(b')=x(b), HT lies on TV line, VT lies on FV line.",
            ],
            interpretation_patterns=[
                "end projectors, distance between projectors, traces distance, midpoint of line, multi quadrant, trapezoidal method, shortest distance from xy.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf2_auxiliary_planes",
            pdf_number=2,
            source_pdf=PDF2_SOURCE_LABEL,
            chapter="Chapter 11: Projections on Auxiliary Planes (pp. 255–268; book pp. 241–254)",
            topic="oblique_auxiliary",
            subtopic="A.I.P., A.V.P., Auxiliary Front/Top Views, True Length of Oblique Lines, Point-View & Edge-View Planes",
            page_numbers=list(range(255, 269)),
            concepts_definitions=(
                "An Auxiliary Plane allows viewing an object parallel or perpendicular to inclined edges/surfaces without rotating the object itself: "
                "1) Auxiliary Vertical Plane (A.V.P.) is perpendicular to HP and inclined at alpha to VP -> ground line x1y1 plotted at alpha to XY in Top View yields an Auxiliary Front View (using original HP heights above XY!). "
                "2) Auxiliary Inclined Plane (A.I.P.) is perpendicular to VP and inclined at theta to HP -> ground line x1y1 plotted at theta to XY in Front View yields an Auxiliary Top View (using original VP depths below XY!)."
            ),
            construction_principles=(
                "Core Transfer Rule: Distance of any point in a new Auxiliary View from x1y1 equals its exact distance in the PREVIOUSLY REPLACED view from XY! "
                "Double-Auxiliary True Shape Sequence: To get Point-View of line -> x1y1 || ab gives True Length a1'b1', then x2y2 perpendicular to a1'b1' gives Point View! "
                "To get True Shape of any skew plane -> x1y1 perpendicular to a Horizontal/True-Length line on the plane gives Edge View, then x2y2 parallel to Edge View gives True Shape!"
            ),
            methods=[
                {"name": "Single Auxiliary A.V.P. / A.I.P.", "rule": "Draw x1y1 at required plane inclination; project perpendicular projectors from kept view; copy perpendicular offsets from replaced view."},
                {"name": "Point View & Minimum Distance Between Skew Lines (Prob 10-29 & Ch. 11)", "rule": "Take x1y1 || Line 1 -> true length -> x2y2 perp to Line 1 true length -> Point View + shortest perpendicular distance to Line 2."},
                {"name": "Plane True Shape by Double Auxiliary Plane", "rule": "Locate horizontal level line in FV -> draw x1y1 perp to its TV for Edge View -> draw x2y2 || Edge View for True Shape."},
            ],
            formulas=[
                "A.V.P. offset conservation: dist_from_x1y1(Aux_FV) == z_above_HP (from original FV)",
                "A.I.P. offset conservation: dist_from_x1y1(Aux_TV) == y_in_front_VP (from original TV)",
            ],
            worked_examples=[
                {"problem": "True length & inclinations of oblique line AB using x1y1 || ab and x2y2 || a'b'", "page": 261, "notes": "Fig. 11-11..11-12 finds TL, theta, and phi cleanly with zero compass rotation."},
                {"problem": "Cube/Prism/Pyramid projected onto A.V.P. & A.I.P.", "page": 263, "notes": "Figs. 11-14..11-18 demonstrate hidden/visible auxiliary edge projection."},
            ],
            diagram_inspection_notes=[
                "Pages 257-267 Figs. 11-2..11-20: Use crisp x1y1, x2y2 subscripts aligned perpendicular to projector direction; viewer arrows point opposite to side of x1y1 where view is drawn.",
            ],
            common_mistakes=[
                "Measuring auxiliary offsets from the WRONG view (e.g., transferring TV distances into an Auxiliary Front View instead of HP heights from FV!).",
            ],
            verification_methods=[
                "Verify True Length line drawn via x1y1 || ab matches sqrt(dx^2 + dy^2 + dz^2) identically.",
            ],
            interpretation_patterns=[
                "auxiliary plane, a.i.p., a.v.p., auxiliary top view, auxiliary front view, point view, edge view, x1y1, skew lines, shortest distance.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf2_planes_traces",
            pdf_number=2,
            source_pdf=PDF2_SOURCE_LABEL,
            chapter="Chapter 12: Projections of Planes — Traces & True vs Apparent Edge Angles (pp. 269–284; book pp. 255–270)",
            topic="planes",
            subtopic="Plane Traces (HT & VT), Perpendicular & Oblique Planes, True Diameter Angle (Locus Beta Construction)",
            page_numbers=list(range(269, 285)),
            concepts_definitions=(
                "Extends Ch. 5 Planes with explicit Plane Traces (H.T. where plane meets HP, V.T. where plane meets VP — collinearly intersecting at XY) "
                "and distinguishes true surface/diameter inclination to VP (phi requiring locus beta construction) vs Top-View apparent inclination!"
            ),
            construction_principles=(
                "Circular/Polygonal Plane True Diameter / Diagonal Inclined to VP (Prob 12-9(b), Fig. 12-15(iv) p. 279): "
                "When diameter AB of a circle tilted by theta to HP makes TRUE angle phi to VP (NOT 'top view makes phi'): draw construction ray at phi below XY, mark TRUE length AB (=D) along it to fix Locus of B, then strike foreshortened Top-View diameter a_2 b_2 to intersect that locus -> yields increased apparent angle beta > phi before projecting final FV!"
            ),
            methods=[
                {"name": "3-Stage Change-of-Position with True Beta Locus Correction (Fig. 12-15(iv))", "rule": "When diagonal/diameter edge makes TRUE angle phi to VP and foreshortened in Stage 2 TV -> construct locus at phi using true edge/diameter length to get beta before rigid TV rotation."},
                {"name": "Direct Apparent Angle in TV (Fig. 12-15(iii))", "rule": "When question states 'top view of diameter makes phi to XY' or resting edge itself stays true-length -> rotate Stage 2 TV directly at angle phi."},
            ],
            worked_examples=[
                {"problem": "Circular lamina inclined 45 to HP with diameter inclined (a) TV 30 to VP vs (b) True 30 to VP", "page": 278, "notes": "Fig. 12-15 contrasts direct rotation vs locus beta correction explicitly."},
            ],
            diagram_inspection_notes=[
                "Pages 275-282 Figs. 12-10..12-19: Resting corner vs edge clearly labeled; thin horizontal loci guide Stage 3 upward projectors.",
            ],
            common_mistakes=[
                "Rotating a foreshortened diameter directly at phi to XY when the question asks for a TRUE inclination phi to VP.",
            ],
            verification_methods=[
                "Verify rigid transformation preserves true edge length in view perpendicular to Stage 2 fold axis.",
            ],
            interpretation_patterns=[
                "trace of plane, oblique plane, perpendicular to hp, diameter inclined to vp, diagonal inclined to vp, locus beta.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf2_solids_spheres",
            pdf_number=2,
            source_pdf=PDF2_SOURCE_LABEL,
            chapter="Chapter 13: Projections of Solids & Spheres in Contact (pp. 285–326; book pp. 271–312)",
            topic="solids",
            subtopic="Polyhedra, Revolution Solids, Auxiliary Plane Method (Method I) vs Change of Position (Method II), Unequal Spheres in Contact",
            page_numbers=list(range(285, 327)),
            concepts_definitions=(
                "Documents BOTH Method I (Auxiliary Plane Method via x1y1 & x2y2, Figs. 13-40..13-46) and Method II (3-Stage Change-of-Position) for solids with axis inclined to both HP & VP, "
                "plus Art. 13-5 Projections of Spheres (equal spheres touching mutually, tetrahedral pyramid of 4 spheres, unequal sphere resting against cone/pyramid/wall)."
            ),
            construction_principles=(
                "Axis-Beta Rule (p. 307 Fig. 13-39): When solid axis length H projects foreshortened as p1-o1 = H*cos(theta) in Stage 2 TV, tilting the axis by TRUE angle phi to VP requires swinging foreshortened TV length H*cos(theta) onto Locus of o1 (constructed using true length H at phi) -> yielding apparent beta > phi! Only if 'top view of axis makes phi to XY' or solid axis lies || HP does TV turn directly by phi. "
                "Two Spheres in Contact (R1, R2): 3D center-to-center distance ALWAYS equals (R1 + R2); in line perpendicular to projection plane, vertical height difference dz = sqrt((R1 + R2)^2 - dx^2)."
            ),
            methods=[
                {"name": "Bhatt Method I: Auxiliary Plane Solid Projection (pp. 308-313)", "rule": "Draw upright FV+TV -> pass x1y1 perpendicular to base/axis at theta -> draw Aux View -> pass x2y2 at phi/beta."},
                {"name": "Bhatt Method II: 3-Stage Change-of-Position with Axis-Beta Locus", "rule": "Stage 1 upright -> Stage 2 tilt at theta -> apply locus beta correction if true phi to VP -> Stage 3 Final View."},
                {"name": "Spheres in Contact True-Length Centerline (Art. 13-5 pp. 315-319)", "rule": "Draw auxiliary/front triangle with hypotenuse = R1 + R2 and horizontal center offset dx to obtain true center elevation."},
            ],
            formulas=[
                "Sphere cluster center separation: d_centers = R_1 + R_2",
                "Equilateral 3-sphere centroid height of 4th sphere: z_4 - z_base = sqrt((2R)^2 - ((2R)/sqrt(3))^2) = 2R * sqrt(2/3)",
                "Apparent axis angle in TV: cos(beta) * cos(theta) = ... / sin(beta) = sin(phi) / cos(theta)",
            ],
            worked_examples=[
                {"problem": "Solid axis inclined to both HP & VP (Method I vs Method II contrast)", "page": 307, "notes": "Fig. 13-39..13-46 cleanly illustrates why true phi produces beta > phi."},
                {"problem": "4 equal spheres in tetrahedral pile & unequal spheres touching (Prob 13-22..13-27)", "page": 315, "notes": "Figs. 13-48..13-56 compute exact contact tangency projections."},
            ],
            diagram_inspection_notes=[
                "Pages 298-319 Figs. 13-27..13-56: Hidden edges behind foremost boundary face use crisp dashes; free-standing/floating spheres show contact point projections cleanly.",
            ],
            common_mistakes=[
                "Drawing foreshortened TV axis directly at phi when question states 'axis is inclined at phi to VP'.",
                "Placing center separation in Top View equal to R1+R2 instead of rotating center line parallel to VP first to find true height.",
            ],
            verification_methods=[
                "Verify 3D rigid solid coordinates match true base edge/height invariants across all stages.",
            ],
            interpretation_patterns=[
                "spheres in contact, unequal spheres, auxiliary solid method, axis inclined to both, freely suspended solid, plumb line.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf2_sections_development",
            pdf_number=2,
            source_pdf=PDF2_SOURCE_LABEL,
            chapter="Chapters 14 & 15 (start): Sections of Solids & Surface Geodesics (pp. 327–369; book pp. 313–355)",
            topic="sections",
            subtopic="BIS Cutting-Plane Line (SP:46), Circle vs Generator Sectioning (Cones & Spheres), Composite Solids & Geodesic Shortest Path",
            page_numbers=list(range(327, 370)),
            concepts_definitions=(
                "Formalizes BIS SP:46 cutting-plane representation (thin chain line thick only at ends & bends with viewing arrows) and sectioning of Spheres (EVERY planar cut of a sphere is a true circle, projecting as an ellipse in tilted views!), "
                "Cones (Circle Method vs Generator Method to derive Circle/Ellipse/Parabola/Hyperbola True Shapes), Composite solids (`half-cone + half-pyramid`, p. 354), "
                "and introduces Ch. 15 Development (pp. 365–369) with Shortest Path / String Wound Around Prism (`Problem 15-6`, p. 369)."
            ),
            construction_principles=(
                "Sphere Cutting Rule (pp. 352-353): An inclined cutting line V.T. of length 2r in FV corresponds to a circle of radius r whose center lies directly beneath the midpoint of V.T. -> plot major axis = 2r perpendicular to XY and project foreshortened minor chords from concentric cuts in FV. "
                "Cone Hyperbola Rule (p. 346 Fig. 14-27): Section plane parallel to axis (vertical/AVP at offset d from axis) cuts horizontal circle sections -> plot straight true-shape ordinates vertically in Aux/Front view!"
            ),
            methods=[
                {"name": "Cone Circle-Slice Method vs Generator Method (pp. 343-346)", "rule": "Slice cone horizontally at multiple heights; intersect horizontal slice circles in TV vertically below V.T. intersection points for clean elliptical/parabolic/hyperbolic curves."},
                {"name": "Section of Sphere Method (pp. 352-353)", "rule": "Bisect V.T. chord -> draw horizontal section diameters at intermediate cut stations -> intersect concentric TV circles vertically."},
                {"name": "Geodesic Shortest Path on Prism Development (Prob 15-6, p. 369)", "rule": "Unfold full lateral development A-B-C-D-E-F-A -> join P to Q with straight line on flat sheet -> project intersection heights back onto prism edges in FV."},
            ],
            formulas=[
                "Sphere section circle radius: r_cut = sqrt(R_sphere^2 - d_plane_center^2)",
                "Conic sections by cone cutting angle alpha (vs semi-apex generator angle gamma): alpha=0 Circle, 0<alpha<90-gamma Ellipse, alpha=90-gamma Parabola, alpha>90-gamma Hyperbola",
            ],
            worked_examples=[
                {"problem": "Cone cut producing Ellipse, Parabola, & Hyperbola True Shapes", "page": 343, "notes": "Pages 343-347 Figs. 14-24..14-29 contrast generator & horizontal-circle slicing."},
                {"problem": "Half-cone + half-hexagonal pyramid composite section (Prob 14-33)", "page": 354, "notes": "Combines straight polygon edges across pyramid half with curved generator intersections across cone half."},
                {"problem": "Shortest distance line P-Q wound around hexagonal prism (Prob 15-6)", "page": 369, "notes": "Fig. 15-8 unfolds prism faces side by side so straight line P-Q maps exact geodesic intersections 1', 2'.. back to FV."},
            ],
            diagram_inspection_notes=[
                "Pages 327-369: Hatched sections strictly use 45 deg uniformly spaced thin parallel lines ONLY over cut solid interior (skip empty hollow cores!); note Part 1 PDF ends cleanly at book p. 355 (PDF p. 369) mid-Ch. 15.",
            ],
            common_mistakes=[
                "Hatching the hollow interior of a hollow cylinder/pipe or drawing V.T. at uniform thickness instead of thick ends.",
                "Approximating shortest surface path on 3D views directly instead of drawing a straight line on the unfolded 2D development first.",
            ],
            verification_methods=[
                "Verify cut edge intersections share identical x coordinate vertically between FV V.T. and TV cut polygon.",
            ],
            interpretation_patterns=[
                "section of sphere, cutting plane, hyperbola section of cone, parabola section of cone, circle method, composite solid, shortest distance development, string around prism.",
            ],
        ),
    ]
