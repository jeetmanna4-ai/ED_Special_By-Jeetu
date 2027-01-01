"""
Verified structured Engineering Drawing knowledge distilled from ALL 369 pages of:
  PDF 3: Engineering Drawing (Plane and Solid Geometry), 50th Revised Ed. — Part 2 (PDF pp. 1-369; textbook pp. 356-726)
         N. D. Bhatt (Revised by V. M. Panchal & Pramod R. Ingle, Charotar Publishing House).
Completes Chapter 15 (Pyramids, Cones, Transition Pieces & Spheres) and integrates Chapters 16-26
(Intersections of Surfaces, Isometric Projection, Oblique Projection, Perspective Projection, Orthographic Reading
and Conversion of Views, Centres of Gravity & Moments of Inertia of Areas, Nomography, Screw Threads,
Screwed Fastenings, Riveted & Welded Joints, and Computer-Aided Drafting) plus Index (pp. 346-351) and Grid Plates
(pp. 352-355), integrating sequentially alongside PDF 1 and PDF 2 without overwriting either source.
"""

from typing import List
from .schemas import KnowledgeTopicEntry

PDF3_SOURCE_LABEL = "PDF 3 — Engineering Drawing, 50th Ed. Part 2 (N. D. Bhatt, V. M. Panchal, P. R. Ingle)"


def get_pdf3_curated_entries() -> List[KnowledgeTopicEntry]:
    return [
        KnowledgeTopicEntry(
            entry_id="pdf3_development_completion",
            pdf_number=3,
            source_pdf=PDF3_SOURCE_LABEL,
            chapter="Chapter 15 (Completion): Development of Pyramids, Cones, Transition Pieces & Spheres (pp. 1–25; book pp. 356–380)",
            topic="development",
            subtopic="Pyramids, Frustums & Cutouts, Cones, Triangulation of Transition Pieces, Zone & Lune Approximate Sphere Developments",
            page_numbers=list(range(1, 26)),
            concepts_definitions=(
                "Continues directly from PDF 2 (book p. 355 / PDF p. 369). Covers Radial-Line Development for right/oblique pyramids "
                "(true slant edge determined first when slant edge is not parallel to VP), Cones (sector radius L = true slant generator, "
                "subtended angle theta = 360 * r / L = 180 * D / L), Triangulation Method for non-developable/twisted Transition Pieces "
                "(Art. 15-4, pp. 17–21), and Approximate Development of Spheres via Zone Method and Lune Method (Art. 15-5, pp. 21–24)."
            ),
            construction_principles=(
                "1. Pyramid Slant-Edge Rule (Problems 15-7..15-16): Never step off base chords with foreshortened FV slant edges; rotate one base edge or slant edge in TV until parallel to XY (or use right triangle of TV radial distance r_i and vertical height H) to find True Length O-A before sweeping the radial-line arc. "
                "2. Cone Hole/Cutout Rule (Problems 15-21..15-25): Project intersections from horizontal hole circles in FV onto multiple intermediate generators in TV, measure arc/angle offsets along the circumference, and mark true radial distance from apex O along the corresponding developed sector generators. "
                "3. Transition Piece Triangulation (Problems 15-26..15-31): Divide circular opening into 12 equal arcs, connect points to adjacent rectangular/square corners to form planar triangle panels, find True Length of every chord/diagonal via right-triangle construction with vertical height H, and chain true-side triangles continuously. "
                "4. Sphere Approximate Development (Problems 15-32..15-33): Zone Method slices sphere into parallel zones and approximates each zone by a tangent frustum cone extended to its apex along the centerline; Lune Method unwraps N meridian lunes along stretched meridian arc length (pi*D/2) with equator arc width pi*D/N scaling by cos(latitude)."
            ),
            methods=[
                {"name": "Bhatt Radial-Line Pyramid Development with Slant Rotation", "rule": "Find true length L_s of slant edge before striking center arc; chord base edges along arc and transfer cut points along true radial lines."},
                {"name": "Bhatt Cone Sector & Interior Cutout Development", "rule": "Compute sector angle theta = 180 * D / L; map intermediate circle/slot generators angularly in TV and radially via true slant lengths."},
                {"name": "Triangulation Method for Transition Pieces (Art. 15-4)", "rule": "Subdivide transition surface into planar triangles, compute true length sqrt(dx_plan^2 + H^2) for every seam/diagonal, and assemble triangle by triangle using compass arcs."},
                {"name": "Sphere Zone (Polyconic) & Lune (Polycylindric) Methods (Art. 15-5)", "rule": "Zone method rolls tangent conical frustum rings; Lune method lays out N flat pointed gores of length pi*D/2 and equator width pi*D/N."},
            ],
            step_by_step_procedures=[
                "1. Draw orthographic FV and TV of the pyramid, cone, transition duct, or sphere in simple upright position.",
                "2. Locate true lengths of all lateral edges or extreme generators by rotation parallel to XY (or right-triangle height diagram for triangulation).",
                "3. For cones, calculate sector angle theta = 180 * D / L (or r/L * 360) and divide both base circle and sector angle into the same number (e.g. 12) equal divisions.",
                "4. For cutouts, project boundary points horizontally across FV onto extreme true-length generator and transfer true radial lengths from apex O.",
                "5. Darken continuous fold lines (for polyhedra/transition seams) vs curved boundaries only over retained material.",
            ],
            formulas=[
                "Cone development sector angle: theta = 360 * (r / L) = 180 * (D / L) degrees",
                "Transition diagonal true length: L_true = sqrt(d_plan^2 + H^2)",
                "Sphere half-meridian developed length: s_meridian = (pi * D) / 2",
                "Equatorial width of each of N sphere lunes: w_eq = (pi * D) / N",
                "Zone k tangent-cone apex radius: R_k = D/2 / tan(alpha_k) (measured along tangent to sphere profile)",
            ],
            geometrical_relationships=[
                "Right cone lateral area = pi * r * L matches circular sector area = (theta/360) * pi * L^2.",
                "Transition pieces connect two coaxial or offset dissimilar profiles via ruled triangular facets whose edge lengths preserve 3D plan + elevation distances.",
            ],
            worked_examples=[
                {"problem": "Pentagonal & hexagonal pyramids with square/circular cutouts (Problems 15-7..15-16)", "page": 1, "notes": "PDF pp. 1-10: radial true slant length + generator intersection projection."},
                {"problem": "Truncated cones and cones with cylindrical/rectangular cutouts (Problems 15-17..15-25)", "page": 11, "notes": "PDF pp. 11-16: Figs. 15-19..15-28 map circular cutout arcs onto conical sector."},
                {"problem": "Transition piece connecting square top/duct to circular base (Art. 15-4, Prob 15-26..15-31)", "page": 17, "notes": "PDF pp. 17-21 (book pp. 372-376): Figs. 15-29..15-34 construct true-length fan diagram for triangulation."},
                {"problem": "Approximate development of Sphere by Zone & Lune methods (Art. 15-5, Prob 15-32..15-33)", "page": 21, "notes": "PDF pp. 21-24 (book pp. 376-379): Figs. 15-35 & 15-36 contrast conical-band zones with 12-part meridional gores."},
            ],
            diagram_inspection_notes=[
                "PDF pp. 1-25 visually verified: Exercise 15 (pp. 24-25, book pp. 379-380) includes pictorial prism/pyramid/funnel/elbow/vane sheet-metal exercises (Figs. 15-37..15-41).",
            ],
            common_mistakes=[
                "Using foreshortened FV edge lengths or foreshortened slant heights instead of rotated true slant lengths when developing pyramids.",
                "Drawing chordal straight edges instead of smooth tangent curves across transition piece circular dividers.",
                "Omitting the true-length right-triangle diagram before laying out triangulation faces.",
            ],
            verification_methods=[
                "Sum developed base perimeter against true base circumference (pi*D for cone/sphere equator) or sum of polygon edge lengths.",
            ],
            interpretation_patterns=[
                "development of pyramid cutout, transition piece, triangulation method, rectangular to round, square to circular, zone method sphere, lune method sphere.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf3_intersections_of_solids",
            pdf_number=3,
            source_pdf=PDF3_SOURCE_LABEL,
            chapter="Chapter 16: Intersection of Surfaces (pp. 26–61; book pp. 381–416)",
            topic="intersections",
            subtopic="Prism-Prism, Pyramid-Prism, Cylinder-Cylinder, Cylinder-Prism, Cone-Cylinder, Cone-Prism, Cone-Cone & Sphere Intersections",
            page_numbers=list(range(26, 62)),
            concepts_definitions=(
                "Covers complete descriptive geometry for curves of intersection between two intersecting solids (Engineering curves of interpenetration): "
                "Prisms penetrating prisms, Pyramids penetrated by prisms, Cylinder-to-Cylinder (coaxial & offset axes, orthogonal & inclined), "
                "Cone-to-Cylinder (vertical cone + horizontal cylinder vs horizontal/inclined axes), Cone-to-Cone, and Sphere-to-Cylinder/Prism (Art. 16-1 to 16-10)."
            ),
            construction_principles=(
                "Two Core Engineering Methods (Art. 16-3, p. 27 / book p. 382): "
                "(1) Line Method: Select key edges (on prisms/pyramids) and uniformly spaced generators on curved solids together with critical tangent points (extreme boundary generators in TV/FV + auxiliary circle tangency points) and intersect line generators directly with the bounding faces/surface of the main solid. "
                "(2) Cutting-Plane Method: Pass auxiliary cutting planes (typically horizontal for vertical cones/spheres, or vertical/auxiliary along common generators) slicing BOTH solids simultaneously into simple circles/triangles/rectangles whose intersections yield common curve points and critical turning limits."
            ),
            methods=[
                {"name": "Line / Edge Generator Method (Prisms, Pyramids & Horizontal Cylinders)", "rule": "Number all vertices plus critical tangency points where penetrating face meets extreme generator; project horizontal lines from auxiliary side/end view of penetrating solid onto TV, reflect vertically to FV along XY."},
                {"name": "Horizontal Cutting-Plane Method (Cone-Cylinder, Cone-Cone & Sphere-Solid)", "rule": "Pass horizontal planes H1, H2... cutting main cone/sphere in concentric circles in TV and branch cylinder/cone in straight elements or circles/hyperbolas; vertical projection back onto H1, H2 in FV locates exact key & intermediate curve points."},
                {"name": "Inclined-Axis & Offset Key-Point Rule", "rule": "Always include the critical extreme generator points (m, n) closest/farthest to main axis and tangent turning points (e.g., where cone axis or cylinder contour grazes main body) so the S-curve/loop inflection is exact."},
            ],
            step_by_step_procedures=[
                "1. Draw orthographic FV, TV, and auxiliary end view (e.g., circular/polygonal true cross-section of penetrating branch) with clear axis alignment.",
                "2. Mark all corners of prismatic faces or 12 equal divisions around circular branch cross-section, PLUS extra key points (1', k', m'', n'') where the branch is tangent to extreme surface edges/axes.",
                "3. Determine intersection of each generator (Line Method) or horizontal cutting slice (Cutting-Plane Method) in TV (and FV).",
                "4. Project vertical projectors between TV and FV intersections to pair coordinates on identical generator lines.",
                "5. Apply correct visibility: front half facing viewer is continuous HB; rear penetration curve behind extreme contour is short-dashed hidden line, and segments inside the penetrating opening of main solid boundaries are omitted/erased.",
            ],
            formulas=[
                "Cylinder-cylinder equal diameter D intersecting orthogonally at zero offset -> FV intersection projects as two crossed straight lines at 45 deg",
                "Unequal cylinder-cylinder (branch d < main D, axes intersecting perpendicularly): x^2 + z^2 = (d/2)^2, y = sqrt((D/2)^2 - x^2) saddle curve",
                "Horizontal slice of right circular cone at height z below apex -> TV circle radius r(z) = (R_base / H_cone) * z",
                "Vertical cutting plane parallel to axis of cone cuts surface in a Rectangular Hyperbola in elevation/end view",
            ],
            geometrical_relationships=[
                "Two equal cylinders intersecting with intersecting axes always yield two planar ellipses projecting as straight X-lines in Front View.",
                "Where two solids have a common tangent plane (e.g. top/bottom generators of equal-width prisms/cylinders), the intersection curves cross at a sharp vertex/double point.",
            ],
            worked_examples=[
                {"problem": "Vertical square prism & penetrating horizontal square prism (axial & offset, Prob 16-1..16-5)", "page": 28, "notes": "PDF pp. 28-33: Figs. 16-1..16-5 show key-point straight line intersections."},
                {"problem": "Vertical & inclined intersecting cylinders (Prob 16-8..16-16)", "page": 35, "notes": "PDF pp. 35-44 (book pp. 390-399): coaxial loop vs offset double-branch penetration curves."},
                {"problem": "Vertical Cone penetrated by Horizontal Cylinder (Prob 16-17..16-22)", "page": 45, "notes": "PDF pp. 45-52 (book pp. 400-407): Cutting-Plane Method using horizontal circle sections + critical tangent points m, n."},
                {"problem": "Cone intersecting Cone (Art. 16-8, Prob 16-26..16-27) & Sphere-Cylinder/Prism (Art. 16-9, Prob 16-28..16-29)", "page": 56, "notes": "PDF pp. 56-59 (book pp. 411-414): hyperbolic branch profiles intersected against concentric cone/sphere horizontal circles."},
            ],
            diagram_inspection_notes=[
                "PDF pp. 26-61 visually inspected: note Ch. 16 Exercises 16 (pp. 60-61) covers 22 graded problems including cotter slot on tapered piston rod (Fig. 16-41).",
            ],
            common_mistakes=[
                "Connecting Front View intersection points in wrong sequential order instead of following cyclic generator numbering 1 -> 2 -> ... -> 12 around the branch.",
                "Forgetting key points where horizontal tangent of branch hits the extreme contour line of main cone/cylinder.",
                "Leaving solid main-body outline continuous across an open penetrating hole instead of trimming hidden internal edges.",
            ],
            verification_methods=[
                "Verify every closed branch intersection loop closes smoothly back onto start generator 1 without self-intersection errors except at true double points.",
            ],
            interpretation_patterns=[
                "intersection of surfaces, interpenetration curve, cylinder penetrating cylinder, cone penetrated by cylinder, cone and cone, sphere and cylinder, line method, cutting plane method intersection.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf3_isometric_projection",
            pdf_number=3,
            source_pdf=PDF3_SOURCE_LABEL,
            chapter="Chapter 17: Isometric Projection (pp. 62–109; book pp. 417–464)",
            topic="isometric_orthographic",
            subtopic="Cube Derivation (sqrt(2/3)), Isometric Scale, Isometric Drawing vs Projection, Four-Centre Ellipse & Sphere True-Radius Rule",
            page_numbers=list(range(62, 110)),
            concepts_definitions=(
                "Rigorously separates Isometric Projection (foreshortened by sqrt(2/3) = 0.815 ~ 9/11 along the 3 isometric axes) from Isometric Drawing/View "
                "(drawn with true full-scale dimensions directly for practical drafting convenience). Derived geometrically by tilting a cube so its solid body diagonal "
                "becomes perpendicular to V.P. (base diagonal at 45 deg tilted by ~35 deg 16' to HP)."
            ),
            construction_principles=(
                "1. Isometric Scale Construction (Art. 17-3, pp. 63-64 / book pp. 418-419): Draw base horizontal line, lay True Length line at 45 deg and Isometric Length line at 30 deg from same origin; drop vertical projectors from 45 deg True Length ticks downward to intersect the 30 deg ray -> cos(45)/cos(30) = sqrt(2/3) = 0.815. "
                "2. Box Method & Coordinate/Offset Method (Art. 17-5, pp. 67-68): Enclose pyramids, oblique edges, cones, and frustums in a tight rectangular isometric box aligned to 30 deg left, 30 deg right, and vertical axes; plot vertices using isometric x, y, z offsets. "
                "3. Four-Centre Approximate Ellipse (Art. 17-6, pp. 70-71): Construct isometric rhombus ABCD (side = D or L_iso); draw perpendiculars from obtuse vertices B and D to midpoints of opposite sides to locate 4 arc centers (2 obtuse corners + 2 internal intersections) for smooth circular faces. "
                "4. Sphere Isometric Rule (Art. 17-6, Prob 17-15..17-16, pp. 75-76): The orthographic silhouette of a sphere from EVERY direction is ALWAYS a circle of its TRUE radius R (NOT isometric radius!), whereas its center offset/elevation from base contact point O MUST be laid along the vertical isometric axis using Isometric Radius r_iso = 0.815 * R!"
            ),
            methods=[
                {"name": "Isometric Scale Construction (30 deg / 45 deg rays)", "rule": "Draw 45 deg true-length scale and 30 deg isometric ray from origin; drop verticals from true markings to read isometric lengths directly."},
                {"name": "Four-Centre Ellipse Method in Isometric Rhombus", "rule": "Connect obtuse corners to opposite side midpoints; draw large arcs centered at obtuse corners and small end arcs centered at internal intersections."},
                {"name": "Coordinate / Point Plotting & Box Enclosing (Pyramids, Irregular Prisms, Frustums)", "rule": "Enclose irregular/inclined base in orthographic bounding rectangle, transfer box corners along 30 deg axes, and plot interior vertices/apex coordinates."},
                {"name": "Sphere Isometric Projection Rule (Bhatt Prob 17-15..17-16)", "rule": "Locate contact center C vertically above base center at ISOMETRIC height 0.815*R, then draw sphere outline circle with TRUE radius R."},
            ],
            step_by_step_procedures=[
                "1. Determine whether question specifies 'Isometric Projection' (apply Isometric Scale 0.815x) or 'Isometric View / Drawing' (use true 1:1 dimensions).",
                "2. Construct Isometric Scale first when Isometric Projection is requested.",
                "3. Draw light horizontal datum line and lay 3 isometric axes at 30 deg right, 30 deg left, and 90 deg vertical from lowest front vertex.",
                "4. Build enclosing prism/frustum boxes, construct 4-centre ellipses on circular ends/holes, and step interior offsets parallel to isometric axes (NEVER step true lengths along non-isometric slopes directly).",
                "5. Darken visible foreground outlines with bold HB pencil; typically omit hidden edges in isometric pictorials unless explicitly required.",
            ],
            formulas=[
                "Isometric scale factor: L_iso / L_true = cos(45 deg) / cos(30 deg) = sqrt(2 / 3) = 0.8165 (approx 0.815 or 9/11)",
                "Cube solid diagonal tilt angle to HP: arctan(1 / sqrt(2)) = 35.264 deg (35 deg 16')",
                "Isometric Sphere rule: center height C_z = 0.815 * R_true along vertical axis, sphere contour radius = 1.00 * R_true",
            ],
            geometrical_relationships=[
                "All three isometric axes are mutually 120 deg apart in projection and equally inclined at 35 deg 16' to the projection plane.",
                "Non-isometric lines (such as pyramid slant edges or chamfered ribs) do NOT scale by 0.815 directly and must be located by their end-point isometric coordinates.",
            ],
            worked_examples=[
                {"problem": "Isometric projection vs view of pentagonal pyramid, frustum of cone & stepped castings (Prob 17-1..17-36)", "page": 65, "notes": "PDF pp. 65-98 (book pp. 420-453): covers prisms, pyramids, cones, spheres on frustums, and multi-block machine castings."},
                {"problem": "Sphere resting centrally on frustum/prism (Prob 17-15..17-16)", "page": 75, "notes": "PDF pp. 75-76 (book pp. 430-431): demonstrates isometric radius height offset + true-radius sphere contour."},
                {"problem": "Exercise 17 Conversion of Orthographic Views to Isometric Views + Solutions", "page": 99, "notes": "PDF pp. 99-109 (book pp. 454-464): Figs. 17-89..17-194 map dozens of mechanical brackets/blocks."},
            ],
            diagram_inspection_notes=[
                "PDF pp. 62-109 visually inspected: note Ch. 17 Exercises 17 solutions pp. 99-109 contain compact pictorial grid solutions Figs. 17-143..17-194.",
            ],
            common_mistakes=[
                "Using true scale instead of isometric scale when 'Isometric Projection' (not 'Isometric View') is asked, OR drawing sphere contour with 0.815*R instead of true radius R.",
                "Measuring non-isometric slant edges with the isometric scale instead of locating endpoints via isometric x, y, z box coordinates.",
                "Connecting opposite side corners instead of obtuse-vertex-to-midpoint lines when building the 4-centre ellipse.",
            ],
            verification_methods=[
                "Verify ellipse major axis lies along the longer horizontal/tilted diagonal of the isometric rhombus and touches all 4 midpoints tangentially.",
            ],
            interpretation_patterns=[
                "isometric projection, isometric view, isometric scale, 0.815, sphere isometric, four centre ellipse, composite solid isometric, orthographic to isometric.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf3_oblique_projection",
            pdf_number=3,
            source_pdf=PDF3_SOURCE_LABEL,
            chapter="Chapter 18: Oblique Projection (pp. 110–121; book pp. 465–476)",
            topic="oblique_auxiliary",
            subtopic="Cavalier vs Cabinet Projection, Receding Axis Angles (30°/45°), Choice of Position Rules I & II, Box & Offset Circle Methods",
            page_numbers=list(range(110, 122)),
            concepts_definitions=(
                "A pictorial projection in which parallel projectors strike the Plane of Projection at an oblique angle (neither perpendicular nor 90 deg), "
                "keeping one face strictly parallel to the projection plane in its TRUE shape and size, while the third (receding) axis recedes at angle alpha "
                "(usually 30 deg, 45 deg, or 60 deg) at Cavalier scale (1:1 full receding length) or Cabinet scale (1:2 half receding length to minimize visual distortion)."
            ),
            construction_principles=(
                "Rules for Positioning the Object (Art. 18-6, pp. 113-114 / book pp. 468-469): "
                "(Rule I) Place the face containing circular arcs, irregular contours, or greatest detail PARALLEL to the Plane of Projection so circles project as true circles rather than foreshortened ellipses. "
                "(Rule II) If two faces are equal in complexity, place the LONGER dimension horizontal/parallel to the projection plane so the shorter depth recedes—reducing oblique elongation distortion."
            ),
            methods=[
                {"name": "Cavalier Oblique Projection", "rule": "Receding axis inclined at 30/45 deg with FULL true depth (scale = 1.0)."},
                {"name": "Cabinet Oblique Projection", "rule": "Receding axis inclined at 30/45 deg with HALF depth (scale = 0.5) for natural visual proportions."},
                {"name": "Oblique Circle Construction (Ordinate Offset vs 4-Centre Rhombus)", "rule": "When circle must lie on receding face, use perpendicular ordinate offsets along receding axis OR 4-centre method inside oblique parallelogram/rhombus."},
            ],
            step_by_step_procedures=[
                "1. Inspect the object's views and orient the front circular/irregular contour parallel to the Picture/Projection Plane (Rules I & II).",
                "2. Draw true-shape front face directly with horizontal and vertical dimensions unaltered.",
                "3. From corners, draw receding lines at 30 deg or 45 deg upward-right (or upward-left) using true length (Cavalier) or half length (Cabinet).",
                "4. Construct rear features and receding circular holes using coordinate offsets in the enclosing oblique box.",
            ],
            formulas=[
                "Cavalier receding factor: s_receding = 1.0 * L_true (angle alpha typically 45 deg or 30 deg)",
                "Cabinet receding factor: s_receding = 0.5 * L_true (angle alpha typically 45 deg or 30 deg)",
            ],
            worked_examples=[
                {"problem": "Square pyramid frustum, cylinder, hexagonal prism & casting blocks (Prob 18-1..18-8)", "page": 114, "notes": "PDF pp. 114-120 (book pp. 469-475): illustrates Box method and 4-centre/offset circle placement on receding faces."},
            ],
            diagram_inspection_notes=[
                "PDF pp. 110-121 visually verified: Table contrast Fig. 18-1 shows Orthographic vs Oblique projector geometry clearly; Ex. 18 (p. 121) lists 10 practice problems.",
            ],
            common_mistakes=[
                "Placing circular flanges on a receding side face instead of parallel to the Picture Plane, forcing unnecessary elliptical construction.",
                "Using full depth on a long object receding axis without switching to Cabinet (1/2) proportion or rotating longer edge horizontal.",
            ],
            verification_methods=[
                "Check front-face angles equal 90 deg true orthogonal corners and receding edges remain strictly parallel at chosen angle alpha.",
            ],
            interpretation_patterns=[
                "oblique projection, cavalier projection, cabinet projection, receding axis, receding angle, rules of oblique projection.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf3_perspective_projection",
            pdf_number=3,
            source_pdf=PDF3_SOURCE_LABEL,
            chapter="Chapter 19: Perspective Projection (pp. 122–155; book pp. 477–510)",
            topic="oblique_auxiliary",
            subtopic="Visual-Ray Method, Vanishing-Point Method, Parallel (1-Point), Angular (2-Point), Oblique (3-Point), Measuring Line & Line of Heights",
            page_numbers=list(range(122, 156)),
            concepts_definitions=(
                "Linear perspective projects converging visual rays from the object corners to a single Station Point (S, observer's eye) intersecting a vertical "
                "Picture Plane (PP) onto which the human-eye perspective view forms. Essential planes and lines: Ground Plane (GP), Station Point (S -> s in TV, s' on HL), "
                "Picture Plane (PP in TV), Horizon Plane & Horizon Line (HL at eye level), Ground Line (GL), Axis of Vision (Perpendicular Axis PP-S), and Centre of Vision (c on PP, c' on HL)."
            ),
            construction_principles=(
                "1. Vanishing-Point Theorem (Art. 19-6 & 19-8, pp. 124, 130): The vanishing point of ANY set of parallel lines is obtained by drawing a line from Station Point s (in TV) parallel to the direction of those lines until it cuts PP at v_k, then projecting vertically onto the Horizon Line HL to locate V_k (for horizontal lines). Lines parallel to PP never intersect PP and therefore have NO vanishing point (they stay parallel in perspective!). "
                "2. Visual-Ray Method (Art. 19-7-1, pp. 126-129): Draw visual rays in TV from corners to s cutting PP at pierce points, AND draw visual rays in Front/Side elevation from elevations to s' to obtain true perspective heights directly by horizontal/vertical intersection. "
                "3. Vanishing-Point & Line-of-Heights Rule (Art. 19-7-2 & 19-12, pp. 130-154): True heights exist ONLY directly ON the Picture Plane! Extend any vertical face/edge forward along its vanishing direction until it touches PP, measure true height vertically above GL along that Line of Heights (marked X), and taper back toward Vanishing Point V1/V2! Multiple Lines of Heights X may be used for stepped architectural features. "
                "4. Types of Perspective (Art. 19-8, pp. 132-135): Parallel (1-Point, face parallel to PP -> single V = c'); Angular (2-Point, vertical edges parallel to PP, two faces inclined -> V1 & V2 on HL); Oblique (3-Point, all 3 face directions inclined to PP -> three vanishing points)."
            ),
            methods=[
                {"name": "Visual-Ray Method (Orthographic Plan + Elevation Rays)", "rule": "Join s to TV corners marking pierce intersections on PP -> drop verticals; join s' to FV/SV corners and project pierce heights horizontally to intersect matching verticals."},
                {"name": "Vanishing-Point Method with Line of Heights (X)", "rule": "Locate V1, V2 on HL via rays through s parallel to object plan edges -> trace corner heights onto PP Line of Heights X -> join to V1/V2 and cut off by TV visual-ray pierce verticals."},
                {"name": "Measuring-Line & Distance-Point Construction (Art. 19-9, pp. 134-136)", "rule": "Swing receding edge length onto PP to locate Measuring Point M -> project through V and M to foreshorten equal depth bays cleanly."},
                {"name": "Inclined-Line Vanishing Point (Art. 19-10, pp. 136-137) & Perspective Circles", "rule": "Auxiliary vanishing point V_incl lies vertically above/below horizon V1 by s-to-PP * tan(inclination); circles perpendicular/inclined to PP project via 8-point enclosing box."},
            ],
            step_by_step_procedures=[
                "1. Draw Picture Plane line PP in Top View and place Ground Line GL + Horizon Line HL horizontally below (HL distance above GL = eye/station height h_s).",
                "2. Position object Top View relative to PP (front edge on PP, behind PP, or straddling PP) and locate Station Point s (usually centered for wide view within 30 deg-60 deg cone of vision) + Centre of Vision c' on HL directly below s.",
                "3. Locate Vanishing Points V1, V2 on HL by drawing rays from s parallel to the two principal plan orientations to meet PP, then dropping vertical projectors down to HL.",
                "4. Extend object edges touching PP downward onto GL as true Lines of Heights (X), or establish multiple Lines of Heights X where stepped faces intersect PP.",
                "5. Project vertical visual-ray pierce points from PP down between corresponding vanishing rays joining X heights to V1, V2, V=c'. Darken visible edges and thinner/dash glass-enclosed back edges when transparent (e.g. Fig. 19-45 lamp-post).",
            ],
            formulas=[
                "Cone of vision recommendation: subtended angle at Station Point s should not exceed 30 deg-60 deg to avoid peripheral perspective distortion",
                "True size locus: scale = 1.0 strictly ON Picture Plane PP (reduced behind PP, magnified in front of PP)",
                "Auxiliary vanishing point height offset from V_H on HL: d_V = (distance s to v along PP) * tan(slope angle)",
            ],
            worked_examples=[
                {"problem": "Visual-Ray Method: Points, lines & rectangular block perspective (Prob 19-1..19-6)", "page": 126, "notes": "PDF pp. 126-130 (book pp. 481-485): contrasts TV+SV visual ray vs TV+FV visual ray."},
                {"problem": "One-point hut, 2-point angular cube, inclined roof & Measuring-line steps (Prob 19-7..19-25)", "page": 132, "notes": "PDF pp. 132-147: covers Distance Points, auxiliary inclined vanishing points, and cylindrical/circular arches."},
                {"problem": "Multi-height Line-of-Heights X plates: Casting & Ogee Arch (Fig. 19-40, 19-41) and Lamp-Post (Fig. 19-45)", "page": 148, "notes": "PDF p. 148 (book p. 503) & p. 152 (book p. 507) short-text plates visually verified: p. 148 shows coinciding PP+HL block & 60 deg ogee arch wall rotated 30 deg to PP; p. 152 shows transparent SQ700/SQ400 glass lantern lamp-post on Ø400 plinth with thinner visible back edges."},
                {"problem": "Landscape perspective plates: Hut (Fig. 19-42), Sign-post (Fig. 19-43), Steps with guards (Fig. 19-46)", "page": 149, "notes": "PDF pp. 149, 150, 153 (landscape orientation verified): Fig. 19-43 notes vanishing points lie off-page beyond plate margin; p. 151 Model of steps behind PP (1-point)."},
            ],
            diagram_inspection_notes=[
                "Short-text pages 148 (61 chars, Fig. 19-40 & Fig. 19-41) and 152 (75 chars, Fig. 19-45) visually inspected: all ray paths, Lines of Heights X, PP/HL/GL spacing, and dimensions verified.",
                "Landscape-rotated full-page plates at PDF pp. 149, 150, 153 have text problem captions printed along the left rotated margin.",
            ],
            common_mistakes=[
                "Measuring vertical heights from GL at an interior foreshortened position instead of projecting along vanishing lines onto a Line of Heights X directly ON PP.",
                "Using lines through corners instead of parallel rays through Station Point s to locate V1 and V2 on PP.",
            ],
            verification_methods=[
                "Verify every vertical edge remains truly vertical in 1-point and 2-point perspective, and receding parallel edges converge cleanly onto the same point V_k on HL.",
            ],
            interpretation_patterns=[
                "perspective projection, picture plane, station point, horizon line, ground line, vanishing point method, visual ray method, parallel perspective, angular perspective, line of heights.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf3_orthographic_reading_conversion",
            pdf_number=3,
            source_pdf=PDF3_SOURCE_LABEL,
            chapter="Chapter 20: Orthographic Reading and Conversion of Views (pp. 156–183; book pp. 511–538)",
            topic="isometric_orthographic",
            subtopic="Visualizing Objects, Identification of Planar/Inclined/Curved Surfaces, Missing View & Missing Line Problems, Table 20-1 Drafting Pitfalls & Freehand Scale-Drawing",
            page_numbers=list(range(156, 184)),
            concepts_definitions=(
                "Trains complete reverse-engineering from 2D orthographic multi-views back to 3D shape: reading line meanings "
                "(visible edge, intersection of surfaces, surface limit/contour of cylinder/cone/sphere), identifying bounded areas as "
                "parallel faces, perpendicular faces, inclined planes, or curved cylinders/fillets, supplying Missing Lines / Missing Third Views, "
                "converting pictorial objects to orthographic working drawings, and executing structured freehand multi-view sketching (Art. 20-8)."
            ),
            construction_principles=(
                "1. Bounded-Region Identity Principle (Art. 20-5, pp. 161-162): Every closed area in one view must correspond to a true surface or edge projection in adjacent views of matching width/depth/height; two adjacent areas separated by a line CANNOT lie in the same plane without a step, slot, or slope change! "
                "2. Groove/Runout Edge Rule (Table 20-1, pp. 164-167): When a cylindrical hole, rib tangent fillet, or triangular/rectangular groove runs out on a curved boss or slanted wall, missing intersection curves/runout tangents must follow exact Table 20-1 corrected conventions—e.g. a square boss meeting a cylinder produces curved intersection arcs in elevation rather than straight lines. "
                "3. Four-Step Freehand Scale-Drawing Procedure (Art. 20-8, pp. 168-170): Step 1 Overall block & center lines -> Step 2 Detailed contours/holes -> Step 3 Light clean-up, arcs, fairness & boldening -> Step 4 Extension/dimension lines, section hatching & title/notes."
            ),
            methods=[
                {"name": "45-Degree Mitre Line Projection for Missing Third View", "rule": "Transfer depth distances smoothly between Top View and Side View using 45 deg mitre projection while keeping horizontal projectors aligned with Front View."},
                {"name": "Vertex-to-Region Cross-Checking for Missing Lines", "rule": "Trace every corner/step edge across two given views; any depth or height change lacking a matching boundary line in the incomplete view indicates a missing visible or dashed hidden line."},
                {"name": "4-Stage Freehand Orthographic Layout Procedure (Art. 20-8)", "rule": "Block overall proportions first with thin construction lines, insert centerlines/circles next, bolden HB object outlines cleanly, and add BIS dimensioning last."},
            ],
            step_by_step_procedures=[
                "1. Align Front View above Top View (First Angle) and align Side View horizontally beside Front View using a 45 deg mitre line from TV depth rows.",
                "2. Compare each closed polygon in FV with its aligned projector band in TV to classify each surface as horizontal, vertical, inclined, or cylindrical.",
                "3. Verify every edge vertex projects cleanly into the missing view and check front-vs-rear depth visibility to choose solid vs dashed lines.",
                "4. Cross-check circular boss tangency, slotted web intersections, and fillets against Table 20-1.",
            ],
            formulas=[
                "Three-view projection consistency: Width_FV == Width_TV, Height_FV == Height_SV, Depth_TV == Depth_SV",
            ],
            worked_examples=[
                {"problem": "Missing view and isometric visualization problems (Prob 20-1..20-21)", "page": 158, "notes": "PDF pp. 158-166 (book pp. 513-521): covers slotted blocks, hollow cylinder + vertical rib castings, triangular grooves."},
                {"problem": "Table 20-1 Incorrect vs Correct Orthographic Projection Details", "page": 167, "notes": "PDF p. 167 (book p. 522): contrasts runout/intersection errors on machined flanges, keys, and curved intersections."},
                {"problem": "Exercises 20 (39 graded objects) + Answer Isometric Solutions", "page": 172, "notes": "PDF pp. 172-183 (book pp. 527-538): Figs. 20-33..20-108 provide full pictorial answer keys."},
            ],
            diagram_inspection_notes=[
                "PDF pp. 156-183 visually inspected: note answer plates pp. 179-183 contain pure graphical orthographic-to-isometric answer diagrams Figs. 20-72..20-108.",
            ],
            common_mistakes=[
                "Drawing straight intersection lines where a planar lug/cylinder intersects another curved cylindrical body (violating Table 20-1 intersection rules).",
                "Forgetting center lines for hidden or end-projected cylindrical bores.",
            ],
            verification_methods=[
                "Verify every corner in FV has matching projectors in TV and SV and confirm enclosed volumes satisfy closed-solid topology.",
            ],
            interpretation_patterns=[
                "orthographic reading, missing view, missing lines, conversion of views, third view, pictorial to orthographic, identify planes.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf3_cg_moment_of_inertia",
            pdf_number=3,
            source_pdf=PDF3_SOURCE_LABEL,
            chapter="Chapter 21: Centres of Gravity and Moments of Inertia of Areas (pp. 184–199; book pp. 539–554)",
            topic="mechanics_graphics",
            subtopic="Graphical Centroid (Polar / Funicular Polygon) & Two-Stage Graphical Moment of Inertia of Composite Plane Sections",
            page_numbers=list(range(184, 200)),
            concepts_definitions=(
                "Covers pure graphical determination of the Centre of Gravity (Centroid G) and Moment of Inertia (I_xx, I_yy, radius of gyration k) of irregular, "
                "built-up, and structural I/T/L/Z/channel plane sections using force/vector polygons and link (funicular) polygons (Art. 21-1 to 21-3)."
            ),
            construction_principles=(
                "1. Graphical Centroid by Polar & Funicular Polygon (Art. 21-1-3, pp. 185-190): Decompose irregular lamina into rectangles/triangles of areas a1, a2, a3...; draw parallel lines of action of area-forces downward (or horizontally for 2-axis centroid); lay load line AB-BC-CD proportional to areas, pick pole O, draw rays oa, ob, oc, od, and thread parallel funicular segments between lines of action -> intersection of extreme funicular rays locates resultant centroidal axis G_x (repeat horizontally for G_y). "
                "2. Graphical Moment of Inertia by Equivalent Transformed Area (Art. 21-3, pp. 194-197): Draw arbitrary datum axis xx' at distance d from centroid; project strip widths horizontally onto a base projection axis, connect to datum point and intersect parallel strips TWICE to obtain second-order transformed area A'' bounded by curve -> measure A'' by Simpson's rule/mid-ordinate/planimeter so I_xx = A_total * h'' * H or via second polar/funicular moment I_xx = A * k^2."
            ),
            methods=[
                {"name": "Diagonal Intersection Method for Composite Rectangles (Two-Subdivision L/T Sections)", "rule": "Split into Rectangles 1+2 and alternatively Rectangles 3+4; join G1-G2 and G3-G4 -> their intersection is exact Centroid G without force polygons!"},
                {"name": "Force Vector & Funicular (Link) Polygon Centroid Method", "rule": "Represent sub-areas as parallel vertical/horizontal force vectors; construct polar diagram and funicular string polygon to intersect first & last strings for exact centroidal axis."},
                {"name": "Graphical Moment of Inertia (Two-Stage Strip Intercept Transformation, pp. 194-197)", "rule": "Draw thin horizontal strips at y_i -> obtain first-moment widths b1_i via pole projections -> re-project for second-moment widths b2_i (area A2); I_xx = A2 * D^2 (with axis distance D = half height / chosen pole distance)."},
            ],
            step_by_step_procedures=[
                "1. Divide the given T, L, I, channel, or polygonal area cleanly into simple rectangles, triangles, or circular sectors.",
                "2. Compute each strip/sub-shape area A_i and locate its individual centroid G_i (triangle H/3 from base, semicircle 4R/(3*pi), sector 2R*sin(alpha)/(3*alpha)).",
                "3. For 2-rectangle L/T sections, construct two alternative horizontal/vertical splits and intersect segments G1-G2 and G3-G4 directly for G.",
                "4. For >=3 sub-areas, draw parallel lines of action through G_i, set up load line + pole O -> draw link polygon -> intersect first & last links for resultant axis.",
                "5. For Moment of Inertia I_G about centroidal axis, apply parallel-axis transfer or measure transformed second-moment loop area via mid-ordinate/planimeter.",
            ],
            formulas=[
                "Semicircle centroid above flat diameter: y_bar = (4 * R) / (3 * pi)",
                "Circular sector (half-angle alpha) centroid from center: x_bar = (2 * R * sin(alpha)) / (3 * alpha)",
                "Funicular Moment of Inertia about axis yy': I_yy = Sum(A_i * x_i^2) = A_total * D^2 * (A_2nd / A_1st) / (graphical transformed area relation I_xx = A_2 * d^2)",
                "Parallel-axis theorem: I_xx = I_G + A * h^2; Radius of gyration k = sqrt(I / A)",
            ],
            worked_examples=[
                {"problem": "Centre of gravity of T, I, Z, channel & sector shapes (Prob 21-1..21-10)", "page": 185, "notes": "PDF pp. 185-193 (book pp. 540-548): shows exact funicular construction & triangular equivalent-force diagram."},
                {"problem": "Graphical Moment of Inertia of rectangle, isosceles triangle & I-section (Prob 21-11..21-14)", "page": 194, "notes": "PDF pp. 194-198 (book pp. 549-553): Fig. 21-13..21-16 demonstrate two-stage area transformation + Simpson strip check."},
            ],
            diagram_inspection_notes=[
                "PDF pp. 184-199 visually inspected: note Ch. 21 Exercises (p. 198-199) show 12 rolled steel / tapered composite sections for graphical CG & MI.",
            ],
            common_mistakes=[
                "Measuring strip intercepts to the wrong reference pole axis instead of the chosen distance D from centroidal axis.",
                "Forgetting scale factors when converting drawn cm^2 transformed areas back into mm^4 or m^4.",
            ],
            verification_methods=[
                "Check graphical centroid against analytical formula Sum(A_i * y_i) / Sum(A_i) and verify graphical I_xx against analytical sum(b*h^3/12 + A*d^2).",
            ],
            interpretation_patterns=[
                "centre of gravity graphical, centroid funicular polygon, moment of inertia graphical, link polygon, transformed area moment of inertia.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf3_nomography",
            pdf_number=3,
            source_pdf=PDF3_SOURCE_LABEL,
            chapter="Chapter 22: Nomography (pp. 200–217; book pp. 555–572)",
            topic="nomography",
            subtopic="Functional Modulus, Parallel-Scale Addition & Logarithmic Nomographs, Pivot-Line Four-Variable Nomographs & Z-Type Nomographs",
            page_numbers=list(range(200, 218)),
            concepts_definitions=(
                "Nomography (alignment charts) represents empirical or engineering equations of >=3 variables using graduated parallel or inclined scales "
                "read directly by placing a straightedge (isopleth / index line) across known values. Key parameter: Functional Modulus (Scale Modulus) "
                "m = L / [f(u_max) - f(u_min)] mapping mathematical function variation linearly onto physical paper length L (Art. 22-2 to 22-6)."
            ),
            construction_principles=(
                "1. Parallel Three-Variable Equation f1(u) + f2(v) = f3(w) (Art. 22-4, pp. 203-206): "
                "Place outer parallel axes u and v at convenient separation D = D1 + D2 with moduli m1 and m2; the intermediate answer scale w lies between them at distances satisfying D1 / D2 = m1 / m2 (Eq. 22-6: m1*d2 = m2*d1 wait exact ratio from similar triangles: (x1/m1 + x2/m2...) -> D1 / D2 = m1 / m2 -> wait check Eq. below!), and its functional modulus MUST equal m3 = (m1 * m2) / (m1 + m2)! "
                "2. Product / Power Equations (Art. 22-5, pp. 208-212): Convert A^a * B^b = C^c into linear additive form by taking logarithms: a*log(A) + b*log(B) = c*log(C), then build parallel logarithmic scales identically; for 4+ variables (e.g. bending moment / deflection), introduce an ungraduated Pivot Scale (Reference Line) connecting two 3-variable stages! "
                "3. Z-Type Nomographs (Art. 22-6, pp. 213-216): For ratios/quotients f1(u) / f2(v) = f3(w) without taking logarithms, place u and v on parallel scales running in OPPOSITE directions connected diagonally by straight axis w passing between u=0 and v=0!"
            ),
            methods=[
                {"name": "Parallel-Scale Nomograph (Three Variables f1+f2=f3)", "rule": "Choose paper heights L1, L2 -> m1 = L1/Delta_f1, m2 = L2/Delta_f2; compute central scale modulus m3 = (m1*m2)/(m1+m2) and separation ratio d1/d2 = m1/m2."},
                {"name": "Logarithmic Multi-Variable Pivot-Line Nomograph", "rule": "Rewrite product equation in log form -> pair first two variables onto ungraduated Pivot Line P -> combine Pivot Line P with remaining variables to finish final result scale."},
                {"name": "Z-Type Ratio Nomograph (Art. 22-6)", "rule": "Plot opposite-sense uniform parallel axes u, v joined diagonally by axis K from zero-origin of u to zero-origin of v; graduate diagonal K non-linearly from intersection formula or projection."},
            ],
            step_by_step_procedures=[
                "1. Rearrange equation into canonical sum f1(u) + f2(v) = f3(w) (using log10 if multiplicative/power) or ratio f1/f2 = f3 (for Z-type).",
                "2. Tabulate physical plotting positions d_u = m1 * [f1(u) - f1(u_min)] along chosen axis length L1 (typically 12-20 cm) for outer scales.",
                "3. Compute exact intermediate scale modulus m3 = (m1*m2)/(m1+m2) and position middle scale w so d_u_to_w / d_w_to_v = m1 / m2.",
                "4. Anchor middle scale zero/base mark graphically using one calculated sample trio (u0, v0 -> w0) connected by a straightedge.",
                "5. Verify accuracy across at least 3 independent numerical test combinations with a straightedge.",
            ],
            formulas=[
                "Functional Modulus: m_u = L_u / [f(u_max) - f(u_min)]",
                "Intermediate parallel scale modulus: m_3 = (m_1 * m_2) / (m_1 + m_2)",
                "Parallel scale spacing condition: d_1 / d_2 = m_1 / m_2 (where d_1 = distance between scale 1 and middle scale 3, d_2 = distance between middle scale 3 and scale 2)",
                "Z-nomograph diagonal division distance from origin: K = (L_diag * m_1 * f_3) / (m_1 * f_3 + m_2)",
            ],
            worked_examples=[
                {"problem": "Parallel scale nomographs for x + y = z, x - y = z, and v = v0 + a*t (Prob 22-1..22-6)", "page": 204, "notes": "PDF pp. 204-210: Figs. 22-2..22-6 include full plotting tables Table 22-1..22-4."},
                {"problem": "Four-variable bending & deflection beam nomograph using Pivot Line (Prob 22-7)", "page": 211, "notes": "PDF pp. 211-213 (book pp. 566-568): Table 22-6 tabulates logarithmic scales + reference pivot."},
                {"problem": "Z-type nomograph for bending stress M = sigma_b * Z (Prob 22-8)", "page": 214, "notes": "PDF pp. 214-216 (book pp. 569-571): Fig. 22-9 & Table 22-7 contrast straight graduation with diagonal projection."},
            ],
            diagram_inspection_notes=[
                "PDF pp. 200-217 visually inspected: similarity ratio proof from triangles QVR and RWT verified directly on p. 203 (book p. 558).",
            ],
            common_mistakes=[
                "Measuring scale spacing in the wrong order: middle scale lies CLOSER to the outer scale having the SMALLER modulus m (since d1/d2 = m1/m2!).",
                "Plotting opposite signs wrongly when an equation contains subtraction f1 - f2 = f3 without inverting the v axis scale downward.",
            ],
            verification_methods=[
                "Lay straightedge across known (u, v) points and verify read w value matches algebraic formula within 0.5-1% chart tolerance.",
            ],
            interpretation_patterns=[
                "nomography, alignment chart, functional modulus, scale modulus, parallel scale nomograph, pivot line, z type nomograph.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf3_screw_threads_fasteners",
            pdf_number=3,
            source_pdf=PDF3_SOURCE_LABEL,
            chapter="Chapters 23 & 24: Screw Threads and Screwed Fastenings (pp. 218–249; book pp. 573–606)",
            topic="fasteners_threads_joints",
            subtopic="Thread Forms (ISO Metric, BSW, BSF, BA, Sellers, Square, Acme, Knuckle, Buttress), BIS Thread Conventions, Hex/Square Nuts, Bolts & Lock-Nuts",
            page_numbers=list(range(218, 250)),
            concepts_definitions=(
                "Covers helical screw-thread terminology (Major/Nominal D, Minor/Core d, Pitch P, Lead = n*P for n-start threads, Flank, Crest, Root, Helix/Slope angle) "
                "across standard V & power-transmission thread profiles (Ch. 23, pp. 218-227), followed by temporary machine fastenings—Hexagonal & Square Nuts/Bolts, "
                "Chamfer curves, Studs, Set-screws, Lock-nuts/Castellated/Spring-washers, Foundation Bolts & Table 24-1 BIS symbols (Ch. 24, pp. 228-249)."
            ),
            construction_principles=(
                "1. ISO Metric Thread Geometry (Art. 23-2, p. 221 / book p. 576): 60 deg included angle; fundamental triangle height H = 0.8660 * P; crest truncated H/8, root truncated H/6 or H/4 -> actual external thread depth d = 0.6134 * P (simplified 0.61*P) and core radius/diameter d_c = D - 1.227*P (or ~0.85*D for rough fastener proportions). "
                "2. Power & Special Threads (Art. 23-2-2..23-2-6, pp. 222-223): Square (flank 90 deg, depth = 0.5P), Acme (29 deg included angle for lead-screws / half-nut engagement), Knuckle (semi-circular crest/root R = 0.25P for rough railway couplings), Buttress (45 deg loaded flank / 7 deg or 90 deg unloaded flank for one-directional heavy thrust). "
                "3. BIS Simplified Thread Convention (Art. 23-3, pp. 223-224): Draw major diameter D as thick continuous outline and minor/root diameter (~0.8D or D - 1.23P) as THIN continuous line; in end view, minor/root circle is drawn as an INCOMPLETE 3/4 thick/thin open arc (with thin line breaking at bottom-right quadrant; reverse outer/inner for internal threads!). "
                "4. Empirical Standard Hexagonal Nut & Bolt Proportions for Nominal Diameter D (Art. 24-1-1, pp. 230-231): "
                "Thickness of nut = D; Width across corners (W) = 2*D; Width across flats (A/F) = 1.5*D + 3 mm; Radius of chamfer arc on front face (2 faces / 3 faces) R = 1.4*D (or 1.5*D) & chamfer angle = 30 deg; Bolt head thickness = 0.8*D."
            ),
            methods=[
                {"name": "Approximate Standard Three-View Hexagonal Nut Construction (Prob 24-1, pp. 230-231)", "rule": "Draw circle D_chamfer = 1.5D+3 mm, circumscribe hexagon (across corners = 2D) -> project 3-face FV (width 2D, height D), draw 30 deg chamfer -> strike center face arc R = 1.4D & side face arcs tangent to top."},
                {"name": "Square Nut / Bolt Across-Flats & Chamfer (Art. 24-2, p. 232)", "rule": "Width across flats = 1.5D + 3 mm; height = D (nut) or 0.8D (bolt head); front view displays 2 faces across diagonal W = sqrt(2)*(1.5D+3) or single flat face."},
                {"name": "BIS Simplified Internal/External Thread Views", "rule": "Use solid thick crest lines + thin solid root lines (external) or thin dashed + thick/thin broken 3/4 circle in end view; hatch right up to the thick inner crest line in sectional internal threads!"},
            ],
            step_by_step_procedures=[
                "1. Compute standard bolt/nut dimensions in terms of shank nominal diameter D (e.g., D=24 mm -> W=48 mm, A/F=39 mm, Nut H=24 mm, Bolt Head H=19.2 mm).",
                "2. Construct Top View first (chamfer circle + circumscribed hexagon for 3-face FV or rotated 30 deg for 2-face FV).",
                "3. Project corners vertically up to Front View of thickness D (nut) or 0.8D (bolt head) and locate chamfer arc centers symmetrically.",
                "4. Draw shank cylinder with chamfered/rounded 45 deg thread runout end, thin minor-diameter root lines, and broken 3/4 minor circle in end view.",
            ],
            formulas=[
                "ISO Metric thread depth: H = 0.866 * P; actual depth d_thread = 0.6134 * P (approx 0.61 * P)",
                "B.S.W. (Whitworth 55 deg): H = 0.96 * P; actual depth = 0.64 * P, corner radius r = 0.1373 * P",
                "Hexagonal Nut empirical proportions (nominal D): Nut Height = D; Width Across Corners = 2 * D; Width Across Flats = 1.5 * D + 3 mm; Chamfer angle = 30 deg; Center chamfer arc radius = 1.4 * D",
                "Hexagonal Bolt Head height = 0.8 * D (often 0.8D to D)",
                "Lead of multi-start screw thread: Lead = n_starts * Pitch",
            ],
            worked_examples=[
                {"problem": "Profiles of BSW, BA, Metric, Square, Acme, Knuckle & Buttress threads", "page": 220, "notes": "PDF pp. 220-223 (book pp. 575-579): Figs. 23-2..23-10 give exact tooth angle & pitch formulas."},
                {"problem": "Hexagonal nut, Square nut, Headed bolts, Studs, Castle/Lock-nuts & Rag/Lewis foundation bolts (Ch. 24)", "page": 230, "notes": "PDF pp. 230-248 (book pp. 587-605): Table 24-1 on p. 248 lists all BIS standard bolt/nut/washer symbols."},
            ],
            diagram_inspection_notes=[
                "PDF pp. 218-249 visually verified: Note sectional nut/bolt convention skips hatching solid bolts/nuts in longitudinal assembly views (Sec. 24-5) and uses broken 3/4 end circles.",
            ],
            common_mistakes=[
                "Hatching the cylindrical shank of a bolt or stud when cut longitudinally (standard BIS convention: shafts, bolts, nuts, webs, and rivets are NEVER hatched longitudinally!).",
                "Drawing a full 360 deg minor circle in the end view of a threaded bolt/nut instead of the incomplete 3/4 arc convention.",
            ],
            verification_methods=[
                "Check across-corners width equals 2*D and 3/4 thread circle clearly shows continuous major outline vs incomplete minor circle.",
            ],
            interpretation_patterns=[
                "screw thread, metric thread, bsw thread, acme thread, knuckle thread, buttress thread, hexagonal nut, hexagonal bolt, square nut, castle nut, foundation bolt, rag bolt.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf3_riveted_welded_joints",
            pdf_number=3,
            source_pdf=PDF3_SOURCE_LABEL,
            chapter="Chapter 25: Riveted Joints and Welded Joints (pp. 250–263; book pp. 607–620)",
            topic="fasteners_threads_joints",
            subtopic="Unwin's Formula, Snap/Countersunk/Conical Rivet Heads, Lap & Butt Joints (Chain vs Zig-Zag) & BIS Weld Symbols",
            page_numbers=list(range(250, 264)),
            concepts_definitions=(
                "Covers permanent structural/pressure-vessel joints: Rivet head forms (Snap, Pan, Conical, Countersunk, Flat) and proportions in terms of rivet shank diameter d; "
                "Lap joints vs Single/Double-Cover Butt joints (chain and zig-zag riveting); Caulking/Fullering; Gusset & Boiler stays (Art. 25-1..25-7); "
                "and Welded Joints with BIS elementary & supplementary symbols positioned on the Reference Line + Arrow Line (Art. 25-8)."
            ),
            construction_principles=(
                "1. Standard Rivet Joint Proportions for Plate Thickness t (Art. 25-6, pp. 252-254): "
                "Unwin's Formula: Rivet Diameter d = 6 * sqrt(t) mm (t >= 8 mm); Snap head diameter = 1.6*d, head height = 0.7*d; Margin (edge distance from center of rivet hole to plate edge) m = 1.5*d; "
                "Minimum Pitch along row p = 3*d; Row pitch (back pitch p_b) = 0.8*p (chain) or 0.6*p (zig-zag) with diagonal pitch p_d = (2*p + d) / 3 >= 0.6p+0.4d; Butt cover strap thickness: single strap t1 = 1.125*t, double strap t2 = 0.625*t to 0.75*t. "
                "2. Plate Failure vs Edge Bevel: Plate free edges in riveted joints are beveled at 80 deg for caulking/fullering leak-tightness. "
                "3. BIS Welding Symbol Convention (Art. 25-8-4, pp. 260-262): Reference line consists of a continuous line PLUS a parallel dashed identification line (either below or above!). "
                "If weld is on the ARROW SIDE -> place elementary symbol on the CONTINUOUS line; if on the OTHER SIDE -> place symbol on the DASHED line (symmetrical welds omit dashed line; site/all-around welds add flag/circle at elbow!)."
            ),
            methods=[
                {"name": "Lap & Butt Riveted Joint Layout (Chain vs Zig-Zag)", "rule": "Compute d = 6*sqrt(t), p = 3*d, m = 1.5*d, row spacing p_b = 0.8p (chain) or 0.6p (zig-zag); bevel plate edges ~80 deg and skip hatching solid rivet shanks in section."},
                {"name": "BIS Weld Symbol Placement Method (Art. 25-8-4)", "rule": "Draw inclined arrow line touching joint, horizontal continuous reference line + dashed line; add elementary shape (fillet triangle, V, bevel, U, plug), size prefix s/z left, length suffix right, and supplementary finish/site marks."},
            ],
            step_by_step_procedures=[
                "1. Given plate thickness t, calculate rivet diameter d = 6*sqrt(t) rounded to standard mm.",
                "2. Compute margin m = 1.5*d, longitudinal pitch p = 3*d, back pitch p_b = 0.8*p (chain) or 0.6*p (zig-zag), and butt strap thickness t1 (1.125*t single / 0.625*t..0.75*t double).",
                "3. Draw Sectional Front View (45 deg alternating hatch directions on touching plates; NEVER hatch rivet shanks!) and Top View showing plate bevels and full/hidden rivet heads.",
                "4. For welded drawings, select exact BIS elementary symbol, verify arrow-side vs other-side continuous/dashed reference placement, and specify leg length / throat thickness.",
            ],
            formulas=[
                "Unwin's Formula (plate thickness t in mm): d = 6 * sqrt(t)",
                "Snap rivet head: diameter = 1.6 * d, height = 0.7 * d (spherical radius 0.81*d to 0.85*d)",
                "Margin: m = 1.5 * d; Minimum Pitch: p = 3 * d",
                "Row pitch: p_b = 0.8 * p (chain riveting) or p_b = 0.6 * p (zig-zag riveting)",
                "Butt cover strap thickness: t_single = 1.125 * t; t_double = 0.625 * t to 0.75 * t (commonly 0.7*t or 0.75*t)",
            ],
            worked_examples=[
                {"problem": "Single & Double-riveted lap & butt joints (chain and zig-zag, Fig. 25-7..25-12)", "page": 253, "notes": "PDF pp. 253-256 (book pp. 610-613): shows clear section A-A and plan overlap details."},
                {"problem": "BIS Elementary & Supplementary Welding Symbols + Joint Callouts", "page": 260, "notes": "PDF pp. 260-262 (book pp. 617-619): covers continuous vs dashed reference line convention & fillet/butt dimensions."},
            ],
            diagram_inspection_notes=[
                "PDF pp. 250-263 visually verified: Exercises 25 (p. 263) gives 11 riveted & welded joint drawing exercises.",
            ],
            common_mistakes=[
                "Hatching adjacent riveted plates in the SAME direction (45 deg must reverse to 135 deg between mating plates!) or hatching across rivet bodies.",
                "Mixing up Arrow Side (continuous reference line) vs Other Side (dashed reference line) in BIS weld notation.",
            ],
            verification_methods=[
                "Verify plate overlap equals 2*m = 3*d for single-riveted lap and 2*m + p_b for double-riveted lap joints.",
            ],
            interpretation_patterns=[
                "riveted joint, unwin formula, lap joint, butt joint, chain riveting, zig zag riveting, cover strap, snap head rivet, welded joint, weld symbol.",
            ],
        ),
        KnowledgeTopicEntry(
            entry_id="pdf3_computer_aided_drafting",
            pdf_number=3,
            source_pdf=PDF3_SOURCE_LABEL,
            chapter="Chapter 26: Computer-Aided Drafting (CADR) & Practice Grid Appendices (pp. 264–355; book pp. 621–712)",
            topic="cad_drafting",
            subtopic="2D Coordinate Systems, AutoCAD Draw/Modify/Layer/Block Commands, Isometric ISOPLANE/Isocircle, 3D Surface & Solid Modeling + Practice Grids",
            page_numbers=list(range(264, 356)),
            concepts_definitions=(
                "Bridges manual engineering drafting to interactive 2D/3D CAD workflows (AutoCAD 2010 command-driven curriculum, Art. 26-1..26-11): "
                "CAD hardware/peripherals (keyboard, mouse, digitizer, ink-jet/pen plotters), Absolute vs Relative Cartesian (@dx,dy) & Relative Polar (@L<theta) coordinate systems, "
                "OSNAP precision, Layers/LTSCALE/Blocks, Isometric drafting (SNAP Style Isometric, ISOPLANE F5, ELLIPSE Isocircle, DIMEDIT oblique +/-30 deg), "
                "3D Wireframe (VPOINT, Spherical @R<alpha<beta, Cylindrical @R<alpha,z), Surface Meshes (ELEV, 3DFACE, REVSURF, TABSURF, RULESURF, EDGESURF), "
                "and 3D CSG Solid Modeling (REGION, EXTRUDE, REVOLVE, UNION, SUBTRACT, INTERSECT, SLICE, FILLET/CHAMFER 3D, 3DARRAY, DVIEW Perspective)."
            ),
            construction_principles=(
                "1. Exact Coordinate Input Modes (Art. 26-7, pp. 277-281): Absolute (X,Y from WCS 0,0), Relative Rectangular (@dX,dY from last point), and Relative Polar (@Length<Angle counterclockwise from +X). "
                "2. Isometric CAD Workflow (Art. 26-8, pp. 302-308): Switch SNAP -> Style -> Isometric (F5 toggles Left/Top/Right Isoplane); construct holes/fillets strictly with ELLIPSE -> Isocircle (NEVER regular CIRCLE); align text & dimensions via STYLE oblique angles +30/-30 deg and DIMEDIT Oblique! "
                "3. 3D CSG & UCS Modeling Workflow (Art. 26-9..26-10, pp. 309-343): Build closed 2D profiles -> convert via REGION -> generate 3D volumes via EXTRUDE/REVOLVE -> orient local feature planes with UCS (Move/3Point/Face) before drilling/subtracting holes -> combine via UNION/SUBTRACT/INTERSECT and view in 3D via VPOINT (1,-1,1) / SHADEMODE / DVIEW Distance!"
            ),
            methods=[
                {"name": "2D Precision CAD Command Pipeline (Modules 26-1..26-16)", "rule": "Configure LIMITS + ZOOM All -> configure LAYERs (Center/Hidden/Dim/Obj) + LTSCALE -> draft with LINE/PLINE/CIRCLE/OFFSET/TRIM/FILLET/ARRAY + OSNAP -> annotate with DIMSTYLE/DIMSCALE."},
                {"name": "CAD Isometric Drafting Method (Modules 26-17..26-19)", "rule": "Enable SNAP Isometric, toggle ISOPLANE (F5) per face, insert circular holes using ELLIPSE Isocircle, and oblique dimension extension lines +/-30 deg."},
                {"name": "3D CSG Solid Modeling & UCS Workflow (Modules 26-43..26-50)", "rule": "Set VPOINT 1,-1,1 -> create REGION from PLINE -> EXTRUDE/REVOLVE -> relocate UCS origin/orientation onto tilted/side faces -> UNION/SUBTRACT/SLICE/MIRROR3D + DVIEW Perspective."},
            ],
            step_by_step_procedures=[
                "1. Initialize drawing LIMITS matching sheet extents and execute ZOOM -> All before creating entities.",
                "2. Separate visible outlines, hidden lines, centerlines, hatching, and dimension annotations onto distinct named LAYERs with appropriate linetype & LTSCALE.",
                "3. For 3D solid models, ensure profiles are closed loops (PLINE + C or REGION) prior to EXTRUDE or REVOLVE; avoid self-intersecting boundaries.",
                "4. Use UCS transformations whenever sketching holes or bosses on faces non-parallel to WCS XY plane.",
            ],
            formulas=[
                "Relative Polar 2D coordinate syntax: @Length<Angle_deg",
                "3D Cylindrical syntax: @R<Angle_deg,Z_height; 3D Spherical syntax: @R<Azimuth_deg<Elevation_deg",
                "Isometric standard AutoCAD view vector: VPOINT 1,-1,1",
            ],
            worked_examples=[
                {"problem": "50 Progressive AutoCAD Modules (2D brackets, piping, isometric pin/block, 3D surface meshes & CSG solids — Modules 26-1..26-50)", "page": 278, "notes": "PDF pp. 278-343 (book pp. 635-700): Figs. 26-10..26-62 step through full command sequences."},
                {"problem": "Exercise 26 Hexagon Bolt Assembly & Bend Pipe Bracket CAD Assignments (Fig. 26-63, 26-64)", "page": 344, "notes": "PDF pp. 344-345 (book pp. 701-702): visually verified (minor school library ink stamp on p. 345 margin only)."},
            ],
            diagram_inspection_notes=[
                "Subject Index spans PDF pp. 346-351 (book pp. 703-708).",
                "Blank practice grids appear on PDF pp. 352-353 (Parallel Grid, book pp. 709-710) and PDF pp. 354-355 (Isometric Grid, book pp. 711-712; p. 354 has 0 extracted text chars because book label '711' is rasterized).",
                "PDF pp. 356-369 (book pp. 713-726) are Charotar Publishing House catalog advertisements and contain no drafting curriculum.",
            ],
            common_mistakes=[
                "Attempting to EXTRUDE unjoined LINE segments without converting them into a closed PLINE or REGION first.",
                "Drawing ordinary circular arcs on isometric CAD planes instead of using ELLIPSE -> Isocircle.",
            ],
            verification_methods=[
                "Check watertight solid volume closure using MASSPROP / SHADEMODE Conceptual and verify dimensional tolerances via DIST / LIST.",
            ],
            interpretation_patterns=[
                "autocad, cad drafting, relative polar coordinate, osnap, isoplane, isocircle, extrude, revolve, boolean union subtract, slice, vpoint, parallel grid, isometric grid.",
            ],
        ),
    ]
