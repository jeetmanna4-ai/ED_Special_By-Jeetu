"""
Modules 1-16 Persistent Engineering Drawing Syllabus & Implementation Status Registry.
Implements Sections 1, 12 & 15 with honest engineering maturity classifications anchored to
verified PDF 1, PDF 2 & PDF 3 references and automated solver/test coverage.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from ..db.models import TopicCapability
from ..db.session import SessionLocal

ImplementationStatus = Literal[
    "not_started",
    "theory_imported",
    "construction_method_documented",
    "algorithm_implemented",
    "2d_drawing_implemented",
    "3d_drawing_implemented",
    "automated_tests_passed",
    "verified_against_reference",
]


class SyllabusCapabilityEntry(BaseModel):
    topic_id: str
    module_number: int
    module_name: str
    topic_name: str
    subtopics: List[str] = Field(default_factory=list)
    theory: str
    input_parameters: List[str] = Field(default_factory=list)
    formulas: List[str] = Field(default_factory=list)
    algorithm: str
    construction_steps: List[str] = Field(default_factory=list)
    drawing_operations: List[str] = Field(default_factory=list)
    validation_rules: List[str] = Field(default_factory=list)
    example_questions: List[str] = Field(default_factory=list)
    expected_results: List[str] = Field(default_factory=list)
    reference_material: List[str] = Field(default_factory=list)
    implementation_status: ImplementationStatus
    test_status: str


def build_syllabus_capabilities() -> List[SyllabusCapabilityEntry]:
    return [
        SyllabusCapabilityEntry(
            topic_id="mod01_fundamentals",
            module_number=1,
            module_name="Module 1: Fundamentals of Engineering Drawing",
            topic_name="intro",
            subtopics=["Drawing Instruments & Sheets (A0-A4)", "Title Blocks & Margins", "BIS Line Conventions", "Single-Stroke Lettering", "Aligned & Unidirectional Dimensioning", "Leader Lines"],
            theory="BIS SP:46 drafting sheet hierarchy, line types/weights (HB/2H/dash/chain), lettering proportions, and dimensioning systems.",
            input_parameters=["construction_type", "length"],
            formulas=["A0 = 841 x 1189 mm (~1 m^2), aspect ratio 1:sqrt(2)", "Thin:Thick line weight ratio >= 1:2"],
            algorithm="BIS line/dimension formatting rules & multi-view annotation layout inside Projection2DViewer.",
            construction_steps=["Establish sheet border", "Assign BIS linetypes", "Insert non-overlapping dimensions and leader callouts"],
            drawing_operations=["polyline", "line", "dimension", "callout"],
            validation_rules=["All dimensions must display units/labels outside object outlines."],
            example_questions=["Draw and dimension a bisecting line of 80 mm with standard construction arcs."],
            expected_results=["True midpoint perpendicular bisector shown with construction arcs."],
            reference_material=["PDF 1 Ch.1-3", "PDF 2 Ch.1-3"],
            implementation_status="verified_against_reference",
            test_status="passed (test_mott_constructions.py, test_geometry.py)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod02_scales",
            module_number=2,
            module_name="Module 2: Scales",
            topic_name="scales",
            subtopics=["Representative Fraction (RF)", "Full/Reducing/Enlarging Scales", "Plain Scale", "Diagonal Scale", "Vernier Scale (Direct & Retrograde)", "Comparative Scale", "Scale of Chords"],
            theory="Maps physical distances accurately onto drawing sheets using Length of Scale = RF x Maximum Length with exact compound subdivision.",
            input_parameters=["scale_type", "rf_numerator", "rf_denominator", "max_length_value", "max_unit", "target_reading"],
            formulas=["RF = Drawing Size / Actual Size", "Area Scale Factor = sqrt(Area_draw / Area_act)", "Volume Scale Factor = cbrt(Vol_draw / Vol_act)", "LOS = RF * Max_Capacity (cm)"],
            algorithm="Automatic missing-RF derivation + unit conversion + oblique division construction (solve_scale_construction).",
            construction_steps=["Calculate RF & LOS in cm", "Draw rectangular scale bar", "Divide primary & secondary units", "Mark target reading"],
            drawing_operations=["polygon", "subdivision_rays", "diagonal_transversals", "red_target_markers"],
            validation_rules=["RF > 0, Max Length >= Target Reading, LOS computed strictly in cm."],
            example_questions=["Construct a diagonal scale of R.F. = 1/4000 to show metres up to 500 m and mark 374 m."],
            expected_results=["LOS = 12.50 cm, 5 primary blocks (100 m), 10 secondary (10 m), 10 diagonal rows (1 m)."],
            reference_material=["PDF 1 Ch.4 pp.35-58", "PDF 2 Ch.4 pp.65-82"],
            implementation_status="verified_against_reference",
            test_status="passed (test_geometry.py::test_scales, test_scale_of_chords_exact_bhatt_geometry)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod03_geometrical_construction",
            module_number=3,
            module_name="Module 3: Geometrical Construction",
            topic_name="intro",
            subtopics=["Line & Angle Bisection", "Line & Circle Division", "Triangles (SSS/SAS/Equilateral/Right)", "Quadrilaterals & Trapeziums", "Regular Polygons (Triangle to Dodecagon)", "External & Internal Tangents", "Arcs & Equal Area Conversion"],
            theory="Pure Euclidean compass-and-straightedge geometric constructions preserving exact arc centers and intersections.",
            input_parameters=["construction_type", "length", "angle_deg", "sides", "radius1", "radius2", "parts"],
            formulas=["Polygon interior angle = ((n-2)*180)/n deg", "Internal tangent auxiliary circle radius = R1 + R2"],
            algorithm="solve_intro_construction in backend/app/geometry/intro_constructions.py.",
            construction_steps=["Draw datum edge/centers", "Strike compass intersection arcs", "Connect exact tangent/polygon points"],
            drawing_operations=["line", "polygon", "compass_arc_segments", "point", "dimension"],
            validation_rules=["Sides >= 3, lengths > 0, internal tangent requires center distance >= R1+R2."],
            example_questions=["Construct a regular hexagon of side 40 mm and bisect an angle of 60 deg."],
            expected_results=["Exact 6-vertex closed polygon with side 40.00 mm."],
            reference_material=["PDF 1 Ch.4", "PDF 2 Ch.5 pp.83-114"],
            implementation_status="automated_tests_passed",
            test_status="passed (13/13 parameterized cases in test_mott_constructions.py)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod04a_cycloidal_curves",
            module_number=4,
            module_name="Module 4: Engineering Curves",
            topic_name="curves",
            subtopics=["Cycloid", "Prolate Cycloid", "Curtate Cycloid", "Epicycloid", "Prolate Epicycloid", "Curtate Epicycloid", "Hypocycloid", "Prolate Hypocycloid", "Curtate Hypocycloid", "Instantaneous-Center Tangent & Normal"],
            theory="Roulettes generated by a point fixed on, outside (prolate), or inside (curtate) a circle rolling without slipping along a line or outside/inside a directing circle.",
            input_parameters=["curve_type", "radius", "directing_radius", "point_offset", "turns", "rolling_direction"],
            formulas=["Cycloid: x = r*t - d*sin(t), y = r - d*cos(t)", "Epicycloid: theta = 360*(r/R)*turns, x = (R+r)cos(p) - d*cos(((R+r)/r)p)", "Hypocycloid: x = (R-r)cos(p) + d*cos(((R-r)/r)p)"],
            algorithm="True 1:1 mm parametric generator with 12-division arcs & contact normal theorem in geometry/curves.py.",
            construction_steps=["Draw rolling/directing circles", "Subtend sector angle theta", "Divide into 12 parts C1..C12", "Plot P1..P12", "Construct Normal N-M & Tangent T-T'"],
            drawing_operations=["circle_arcs", "center_locus_arc", "radial_spokes", "curve_polyline", "tangent_normal"],
            validation_rules=["Rolling & directing radii positive; 1 revolution spans exact subtended angle theta = 360*(r/R); never substitute curve types."],
            example_questions=["Draw an epicycloid for a rolling circle of 50 mm diameter rolling externally on a directing circle of 150 mm diameter for one revolution."],
            expected_results=["r=25 mm, R=75 mm, theta=120.00 deg, start/end contacts at radius 75 mm."],
            reference_material=["PDF 1 Ch.5", "PDF 2 Ch.6 pp.130-137"],
            implementation_status="verified_against_reference",
            test_status="passed (test_curves_and_conics.py)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod04b_involutes_spirals_other_curves",
            module_number=4,
            module_name="Module 4: Engineering Curves",
            topic_name="curves",
            subtopics=["Involute of Circle", "Involute of Triangle/Square/Pentagon/Hexagon", "Archimedean Spiral", "Logarithmic Spiral", "Hyperbolic Spiral", "Cylindrical Helix", "Conical Helix", "Catenary", "Evolute", "Lissajous Curves"],
            theory="Unwound-string loci, polar spirals, 3D helices, catenary equilibrium, evolute curvature loci, and harmonic Lissajous figures.",
            input_parameters=["curve_type", "radius", "pitch", "turns", "sides"],
            formulas=["Circle Involute: x = r(cos t + t sin t), y = r(sin t - t cos t)", "Archimedean: r = a*theta", "Hyperbolic: r*theta = a", "Catenary: y = a(cosh(x/a)-1)"],
            algorithm="geometry/curves.py vertex-centered circular polygon arcs, polar spirals, 3D FV+TV helices, and analytical normals.",
            construction_steps=["Construct base circle/polygon or pole", "Divide angular/perimeter intervals", "Trace unwound tangents or circular arcs", "Join curve + Tangent & Normal"],
            drawing_operations=["circle_arcs", "tangent_rays", "3d_helix_lines", "curve_polyline"],
            validation_rules=["Polygon involutes use true circular arcs centered at each vertex of radius k*side; no straight chord shortcuts."],
            example_questions=["Draw an involute of a square of side 30 mm with tangent and normal."],
            expected_results=["Four 90 deg circular arcs of radii 30, 60, 90, 120 mm summing to 120 mm perimeter."],
            reference_material=["PDF 2 Ch.6 pp.138-154"],
            implementation_status="verified_against_reference",
            test_status="passed (test_curves_and_conics.py, test_geometry.py)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod04c_conic_sections",
            module_number=4,
            module_name="Module 4: Engineering Curves (Conic Sections)",
            topic_name="conics",
            subtopics=["Ellipse (Concentric Circle, Rectangle/Oblong, Arcs of Circles, Focus-Directrix, Trammel, Tangent)", "Parabola (Focus-Directrix, Rectangle, Ordinate, Tangent Triangle Envelope)", "Hyperbola (Focus-Directrix, Rectangular Hyperbola Asymptotes, Tangent)"],
            theory="Locus of a point moving so distance to Focus divided by distance to Directrix equals constant eccentricity e (<1 Ellipse, =1 Parabola, >1 Hyperbola).",
            input_parameters=["conic_type", "method", "major_axis", "minor_axis", "focus_directrix_dist", "eccentricity", "base_width", "height", "point_x", "point_y"],
            formulas=["Ellipse: (x/a)^2 + (y/b)^2 = 1, c = sqrt(a^2-b^2), e = c/a", "Parabola: e = 1, y^2 = 2*DF*(x - DF/2)", "Rectangular Hyperbola: x*y = x0*y0"],
            algorithm="geometry/conics.py dedicated mathematical constructions preserving requested method & dimensions.",
            construction_steps=["Establish axes/directrix/focus", "Apply method-specific projectors/arcs/envelopes", "Join curve + Tangent & Normal"],
            drawing_operations=["axes", "directrix", "compass_arcs", "tangent_envelopes", "curve_polyline"],
            validation_rules=["Ellipse e < 1; Parabola e = 1; Hyperbola e > 1; reject contradictory eccentricities."],
            example_questions=["Draw a parabola when focus is 50 mm from the directrix; draw a rectangular hyperbola through P(40, 30)."],
            expected_results=["VF = VD = 25.00 mm (|PF|=|PM|); rectangular hyperbola satisfies x*y = 1200 mm^2."],
            reference_material=["PDF 1 Ch.5", "PDF 2 Ch.6 pp.115-130"],
            implementation_status="verified_against_reference",
            test_status="passed (test_curves_and_conics.py, test_geometry.py)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod05_projection_points",
            module_number=5,
            module_name="Module 5: Projection of Points",
            topic_name="points",
            subtopics=["First/Second/Third/Fourth Quadrants", "Above/Below/On HP", "In Front Of/Behind/On VP", "Front/Top/Side Views", "XY Reference Alignment"],
            theory="Orthographic unfolding of HP 90 deg clockwise around XY: First-Angle projects above HP above XY and in-front-of VP below XY.",
            input_parameters=["label", "hp_dist", "hp_pos", "vp_dist", "vp_pos", "convention"],
            formulas=["Above/Below HP -> FV ordinate +-hp_dist", "In front/Behind VP -> TV ordinate -/+vp_dist"],
            algorithm="geometry/points.py non-overlapping dimension placement & thin arrow leader callouts.",
            construction_steps=["Draw XY reference line", "Draw vertical projector", "Mark FV (a') and TV (a)", "Add HP/VP dimensions and callouts"],
            drawing_operations=["xy_line", "projector", "point", "dimension", "callout"],
            validation_rules=["HP & VP distances >= 0; 'on' forces distance = 0."],
            example_questions=["A point A is situated 30 mm above HP and 40 mm in front of VP."],
            expected_results=["a' at +30 mm above XY, a at -40 mm below XY."],
            reference_material=["PDF 1 Ch.7", "PDF 2 Ch.9 pp.203-208"],
            implementation_status="verified_against_reference",
            test_status="passed (test_geometry.py, test_api.py)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod06_projection_lines",
            module_number=6,
            module_name="Module 6: Projection of Straight Lines",
            topic_name="lines",
            subtopics=["Parallel/Perpendicular Lines", "Lines Inclined to HP & VP", "All Four Quadrants", "True vs Apparent Lengths & Angles (theta, phi, alpha, beta)", "Rotation Method", "Horizontal & Vertical Traces (HT, VT)", "Contradiction Detection"],
            theory="Trapezoidal/rotation projection solving cos(theta)=TL_tv/TL, cos(phi)=TL_fv/TL and exact collinearity of HT/VT with a-b and a'-b'.",
            input_parameters=["label_start", "label_end", "solve_mode", "true_length", "theta_deg", "phi_deg", "alpha_deg", "beta_deg", "start_hp_dist", "start_vp_dist", "vt_dist", "ht_dist", "quadrant"],
            formulas=["theta + phi <= 90 deg", "tan(theta) = tan(alpha)*cos(phi)? Closed-form: z = TL*cos(beta)/... exact spherical cosine system"],
            algorithm="resolve_line_geometry_params & solve_line_projection in geometry/lines.py.",
            construction_steps=["Mark end A projections", "Construct true length / locus lines", "Rotate apparent lengths onto loci", "Locate HT & VT"],
            drawing_operations=["xy_line", "locus_lines", "compass_rotation_arcs", "fv_tv_lines", "trace_points"],
            validation_rules=["Rejects theta+phi > 90 deg, alpha+beta contradictions, and inconsistent VT-in-same-quadrant conditions."],
            example_questions=["A line AB is 75 mm long, FV=45 deg, TV=60 deg, A is 15 mm above HP, find theta, phi, HT & VT."],
            expected_results=["theta=26.565 deg, phi=50.768 deg, FV=47.43 mm, TV=67.08 mm."],
            reference_material=["PDF 1 Ch.8", "PDF 2 Ch.10 pp.209-254"],
            implementation_status="verified_against_reference",
            test_status="passed (test_line_apparent_angles_vt_problem_10, test_api.py)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod07_projection_planes",
            module_number=7,
            module_name="Module 7: Projection of Planes",
            topic_name="planes",
            subtopics=["Triangular, Square, Rectangular, Pentagonal, Hexagonal & Circular Laminae", "Surface Inclined to HP & VP", "Resting on Edge/Corner", "Three-Stage Change of Position Method", "Auxiliary Plane Method"],
            theory="Rigid 3-stage projection: true shape -> surface inclined at theta to HP -> final TV rotated to phi/beta to VP.",
            input_parameters=["shape", "size", "width", "theta_hp_deg", "phi_vp_deg", "convention"],
            formulas=["Apparent edge length = true_edge * cos(theta_hp)"],
            algorithm="solve_plane_projection in geometry/planes.py generating synchronized 3D & 3-stage 2D projections.",
            construction_steps=["Stage 1: True shape parallel HP", "Stage 2: Tilt surface at theta to HP", "Stage 3: Rotate edge/diagonal to VP & project FV"],
            drawing_operations=["polygon", "projectors", "stage_labels", "dimensions"],
            validation_rules=["theta_hp + phi_vp physical consistency checked."],
            example_questions=["A regular hexagonal lamina of 30 mm side rests on HP with surface inclined at 45 deg to HP and edge at 30 deg to VP."],
            expected_results=["3-stage orthographic views plus tilted 3D lamina mesh."],
            reference_material=["PDF 1 Ch.9", "PDF 2 Ch.12 pp.269-284"],
            implementation_status="verified_against_reference",
            test_status="passed (test_geometry.py::test_planes_all_shapes)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod08_projection_solids",
            module_number=8,
            module_name="Module 8: Projection of Solids",
            topic_name="solids",
            subtopics=["Prisms (Triangular/Square/Pentagonal/Hexagonal)", "Pyramids (Triangular/Square/Pentagonal/Hexagonal)", "Cube/Cuboid/Tetrahedron/Octahedron/Cylinder/Cone/Sphere", "Axis Inclined to HP/VP/Both", "Resting on Base/Edge/Corner/Generator/Face"],
            theory="Rigid 3D mesh transformations across 3 Change-of-Position stages with hidden/visible edge visibility classification.",
            input_parameters=["solid_type", "base_size", "height", "width", "axis_hp_deg", "axis_vp_deg", "resting_on", "face_vp_orientation", "convention"],
            formulas=["Generator cone tilt axis_hp = 90 - arctan(R_base / H)", "Apparent axis angle beta corrected via H*cos(theta) locus"],
            algorithm="solve_solid_projection + multi_case sub-parts solver in geometry/solids.py.",
            construction_steps=["Stage 1: Upright solid true base + axis height", "Stage 2: Tilt to HP / resting condition", "Stage 3: Orient to VP + project final visibility"],
            drawing_operations=["3d_solid_mesh", "2d_polygons", "dashed_hidden_edges", "axis_dash_dot"],
            validation_rules=["Never substitute solid_type or resting_on condition."],
            example_questions=["A cone of base diameter 50 mm and axis 60 mm rests on HP on one of its generators with axis parallel to VP."],
            expected_results=["axis_hp_deg = 22.62 deg, axis_vp_deg = 0 deg, 3-stage synced FV/TV/3D."],
            reference_material=["PDF 1 Ch.10", "PDF 2 Ch.13 pp.285-326"],
            implementation_status="verified_against_reference",
            test_status="passed (test_geometry.py::test_solids_all_types, test_api.py)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod09_sections_of_solids",
            module_number=9,
            module_name="Module 9: Sections of Solids",
            topic_name="sections",
            subtopics=["BIS Section Plane Representation", "Section of Prism, Pyramid, Cylinder, Cone, Cube, Tetrahedron", "Hatching at 45 deg", "True Shape of Section"],
            theory="3D plane-mesh intersection + auxiliary view parallel to VT/HT displaying hatched cut interior and true shape.",
            input_parameters=["solid_type", "base_size", "height", "section_angle_hp_deg", "section_height_z", "convention"],
            formulas=["Exact edge-plane intersection t = (z0 + x*tan(alpha) - z1) / (dz - dx*tan(alpha))"],
            algorithm="solve_section_of_solid in geometry/sections.py.",
            construction_steps=["Draw solid FV & TV", "Draw section plane VT", "Project cut intersections to TV", "Construct hatched True Shape"],
            drawing_operations=["section_plane_line", "hatch_polygon", "true_shape_view"],
            validation_rules=["Section cut intersections align vertically between FV and TV."],
            example_questions=["A square pyramid of base 35 mm and axis 65 mm is cut by a section plane at 45 deg to HP at 30 mm height."],
            expected_results=["Truncated 3D solid, sectional TV, and rotated True Shape polygon."],
            reference_material=["PDF 1 Ch.11", "PDF 2 Ch.14 pp.327-355"],
            implementation_status="verified_against_reference",
            test_status="passed (test_geometry.py)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod10_development_surfaces",
            module_number=10,
            module_name="Module 10: Development of Surfaces",
            topic_name="development",
            subtopics=["Parallel-Line Development (Prisms/Cylinders)", "Radial-Line Development (Pyramids/Cones)", "Truncated & Frustum Developments", "Transition Pieces (Triangulation — documented)", "Sphere Zone/Lune (documented)"],
            theory="Unwraps lateral surfaces of polyhedra, cylinders, and cones at exact true lengths and sector angles.",
            input_parameters=["solid_type", "base_size", "height", "cut_angle_deg", "cut_height_z", "convention"],
            formulas=["Prism/Cylinder stretch-out = n*side or pi*D", "Cone slant L = sqrt(R^2 + H^2), sector angle theta = (R/L)*360 deg"],
            algorithm="solve_development in geometry/development.py.",
            construction_steps=["Obtain true slant/vertical edges", "Lay stretch-out or sector arc", "Transfer cut edge heights", "Darken developed boundary"],
            drawing_operations=["development_view", "fold_lines", "sector_arc"],
            validation_rules=["Cones verify theta = (R/L)*360 deg; transition triangulation/sphere zone-lune documented from PDF 3."],
            example_questions=["Draw the development of a cone of base diameter 50 mm and height 60 mm."],
            expected_results=["L = 65.00 mm, sector angle = 138.46 deg."],
            reference_material=["PDF 1 Ch.12", "PDF 3 Ch.15 pp.1-25"],
            implementation_status="automated_tests_passed",
            test_status="passed (test_geometry.py::test_development_pyramid_no_unbound_error)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod11_intersection_surfaces",
            module_number=11,
            module_name="Module 11: Intersection of Surfaces",
            topic_name="intersections",
            subtopics=["Prism-Prism Intersection", "Cylinder-Cylinder Intersection", "Cone-Cylinder Intersection", "Pyramid-Prism & Cone-Cone (documented)"],
            theory="Determines 3D curves of interpenetration using Line/Generator Method & Horizontal Cutting-Plane Method.",
            input_parameters=["intersection_type", "main_size", "branch_size", "main_height", "branch_length"],
            formulas=["y = sqrt(R_main^2 - x^2), z = +/- sqrt(r_branch^2 - x^2)"],
            algorithm="solve_intersection_of_solids in geometry/intersections.py.",
            construction_steps=["Draw main & branch FV/TV/SV", "Project key & intermediate generators", "Plot visible/hidden intersection curve"],
            drawing_operations=["solid_outlines", "intersection_polyline", "dashed_hidden_curve"],
            validation_rules=["Supports prism_prism, cylinder_cylinder, cone_cylinder solvers; sphere/cone-cone documented from PDF 3 Ch.16."],
            example_questions=["Determine curve of intersection between vertical cylinder 50 mm dia and horizontal cylinder 32 mm dia."],
            expected_results=["Closed visible/hidden penetration curve plotted on FV & TV."],
            reference_material=["PDF 1 Ch.13", "PDF 3 Ch.16 pp.26-61"],
            implementation_status="automated_tests_passed",
            test_status="passed (3/3 cases in test_mott_constructions.py::test_intersections_of_solids)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod12_13_isometric_orthographic",
            module_number=12,
            module_name="Modules 12 & 13: Orthographic & Isometric Drawing",
            topic_name="isometric_orthographic",
            subtopics=["First-Angle & Third-Angle Orthographic Views", "FV/TV/SV Arrangement", "45 deg Mitre Transfer", "Isometric Scale (sqrt(2/3) = 0.815)", "Isometric View vs Projection", "Isometric Cube/Cylinder/Cone/Circle/Composite Blocks"],
            theory="Maps 3D CAD blocks both into synchronized FV/TV/SV orthographic multi-views and 30 deg isometric axonometric views.",
            input_parameters=["block_type", "length", "width", "height", "isometric_mode", "convention"],
            formulas=["Isometric Foreshortening L_iso / L_true = sqrt(2/3) = 0.8165 (approx 0.815)"],
            algorithm="solve_isometric_orthographic in geometry/isometric_orthographic.py.",
            construction_steps=["Construct box frame along 30 deg/90 deg axes or XY/45 deg mitre", "Plot circles via 4-centre method", "Project visible & hidden features"],
            drawing_operations=["3d_block_mesh", "fv_tv_sv_polygons", "mitre_lines"],
            validation_rules=["Strict separation between isometric_projection (0.815 scale) and isometric_view (1:1)."],
            example_questions=["Draw isometric view of a cube of 40 mm side; convert L-bracket to First-Angle views."],
            expected_results=["Synchronized 3D block and FV/TV/SV 2D projections."],
            reference_material=["PDF 1 Ch.14-15", "PDF 3 Ch.17 pp.62-109 & Ch.20 pp.156-183"],
            implementation_status="verified_against_reference",
            test_status="passed (test_geometry.py::test_isometric_and_orthographic_variants)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod14_oblique_auxiliary_perspective",
            module_number=14,
            module_name="Module 14: Auxiliary, Oblique & Perspective Projection",
            topic_name="oblique_auxiliary",
            subtopics=[
                "Auxiliary Front & Top Views (x1y1)",
                "Cavalier Oblique (1:1)",
                "Cabinet Oblique (1:2)",
                "One-Point & Two-Point Perspective Projection (Visual Ray & Vanishing Point)",
            ],
            theory="Auxiliary inclined planes (AIP/AVP) reveal true shapes of slanted faces; Oblique keeps front face true while receding at 30/45 deg; Perspective converges visual rays from Station Point through Picture Plane onto Horizon Line Vanishing Points.",
            input_parameters=["mode", "projection_type", "perspective_type", "length", "width", "height", "aux_angle_deg", "eye_height", "station_dist", "object_angle_deg"],
            formulas=["Cavalier depth = 1.0*L; Cabinet depth = 0.5*L", "Perspective piercing t = ds / (Y - Y_sp)"],
            algorithm="solve_oblique_projection, solve_auxiliary_projection & solve_perspective_projection in geometry/oblique_auxiliary.py.",
            construction_steps=["Set PP, HL, GL & SP (Perspective) or AIP x1y1", "Trace visual rays & vanishing points", "Complete visible and dashed hidden edges"],
            drawing_operations=["3d_mesh", "oblique_rays", "auxiliary_view", "perspective_vanishing_rays"],
            validation_rules=["Oblique, Auxiliary, and 1/2-Point Perspective solvers verify PP, HL, GL, SP, and VP constraints automatically."],
            example_questions=["Draw two-point perspective of block 45 x 30 x 35 mm inclined 30 deg to PP."],
            expected_results=["Converging perspective edges meeting VP1/VP2 on Horizon Line HL."],
            reference_material=["PDF 2 Ch.11 pp.255-268", "PDF 3 Ch.18-19 pp.110-155"],
            implementation_status="automated_tests_passed",
            test_status="passed (test_mott_constructions.py & test_professor_course.py)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod15_machine_drawing_mechanisms",
            module_number=15,
            module_name="Module 15: Machine Drawing & Mechanisms",
            topic_name="mechanisms_gears",
            subtopics=[
                "Cam Profile (SHM/Uniform Velocity/Uniform Acceleration)",
                "Involute Spur Gear Teeth",
                "Slider-Crank Locus",
                "Hexagonal Nut & Bolt (M-series empirical proportions)",
                "ISO Metric Screw Thread & Single-Riveted Lap Joint (Unwin d=6*sqrt(t))",
                "Couplings, Bearings & Multi-Part Assemblies (NOT STUDIED / candidate clarification)",
            ],
            theory="Kinematics & cam-follower displacement profiles plus involute tooth geometry computed parametrically alongside BIS empirical hexagonal nuts, ISO V-threads, and Unwin riveted lap joints; complex assemblies require explicit clarification.",
            input_parameters=["mode", "motion_type", "base_radius", "lift", "module", "teeth", "crank_radius", "rod_length", "bolt_diameter", "thread_pitch", "plate_thickness"],
            formulas=["Pitch Diameter = module * teeth; Base Circle = Pitch * cos(20 deg)", "Hex Nut Across Flats = 1.5D + 3", "Unwin rivet d = 6*sqrt(t)"],
            algorithm="solve_mechanism_cam_gear & solve_fastener_joint in geometry/mechanisms_gears.py.",
            construction_steps=["Compute empirical/kinematic proportions", "Construct chamfer arcs, tooth involutes, or unhatched rivet shanks", "Annotate dimensions cleanly"],
            drawing_operations=["cam_profile", "gear_tooth_arcs", "linkage_bars", "hex_nut_chamfer", "riveted_lap_section"],
            validation_rules=["Cam, Gear, Slider-Crank, Hexagonal Nut, Screw Thread, and Riveted Joint solvers verified by automated tests; multi-part assemblies flagged NOT STUDIED."],
            example_questions=["Draw a standard hexagonal nut for 24 mm diameter bolt.", "Draw single-riveted lap joint for 16 mm plates."],
            expected_results=["Across flats 39.0 mm / Unwin rivet dia 24.0 mm with unhatched rivet shank."],
            reference_material=["PDF 2 Ch.7 pp.165-182", "PDF 3 Ch.23-25 pp.218-263"],
            implementation_status="automated_tests_passed",
            test_status="passed (test_mott_constructions.py & test_professor_course.py)",
        ),
        SyllabusCapabilityEntry(
            topic_id="mod16_cad_advanced_drafting",
            module_number=16,
            module_name="Module 16: CAD, Tolerance & Advanced Drafting",
            topic_name="cad_drafting",
            subtopics=["2D/3D Coordinate Systems", "Layers, Linetypes, Hatching & Blocks", "ISOPLANE & CSG Boolean Solids (EXTRUDE/REVOLVE/UNION/SUBTRACT)", "Interactive 2D SVG/DXF/PDF & 3D WebGL Viewport", "GD&T, Fits & Surface Finish Rules (documented from references)"],
            theory="Bridges manual BIS drafting conventions directly to coordinate-based 2D SVG/DXF export, WebGL 3D solid rendering, and AutoCAD CSG command procedures.",
            input_parameters=["coordinates", "layers", "scale", "export_format"],
            formulas=["Relative Polar @L<theta; 3D VPOINT 1,-1,1"],
            algorithm="Interactive StudioWorkspace + Projection2DViewer + Viewport3D + DXF/PDF/SVG exporters; AutoCAD 2D/3D command pipeline documented from PDF 3 Ch.26.",
            construction_steps=["Compute exact 2D/3D geometry", "Assign BIS linetypes/layers", "Render synchronized 2D/3D viewports & export DXF/PDF"],
            drawing_operations=["svg_2d", "webgl_3d", "dxf_export", "pdf_plate_export"],
            validation_rules=["All coordinate exports preserve mm scale consistency; GD&T tolerances documented as construction_method_documented."],
            example_questions=["Export synchronized 2D CAD DXF & PDF plate with interactive 3D inspection."],
            expected_results=["Watertight 3D WebGL model + crisp black-on-white 2D CAD drawing & DXF export."],
            reference_material=["PDF 3 Ch.26 pp.264-355"],
            implementation_status="construction_method_documented",
            test_status="2D/3D UI & DXF/PDF runtime implemented; GD&T rules documented in PDF knowledge base",
        ),
    ]


CAPABILITY_CATALOG: List[SyllabusCapabilityEntry] = build_syllabus_capabilities()
_CAP_LOGGER = logging.getLogger("knowledge.capabilities")


def sync_capabilities_to_db(session_factory=SessionLocal) -> int:
    """Persist structured Module 1-16 topic capability records in SQLAlchemy storage."""
    try:
        with session_factory() as db:
            now = datetime.now(timezone.utc)
            for item in CAPABILITY_CATALOG:
                row = db.query(TopicCapability).filter(TopicCapability.topic_id == item.topic_id).first()
                payload = item.model_dump()
                if row:
                    row.module_number = item.module_number
                    row.module_name = item.module_name
                    row.topic_name = item.topic_name
                    row.subtopic = ", ".join(item.subtopics[:4])[:255]
                    row.implementation_status = item.implementation_status
                    row.test_status = item.test_status
                    row.spec_json = payload
                    row.updated_at = now
                else:
                    db.add(
                        TopicCapability(
                            topic_id=item.topic_id,
                            module_number=item.module_number,
                            module_name=item.module_name,
                            topic_name=item.topic_name,
                            subtopic=", ".join(item.subtopics[:4])[:255],
                            implementation_status=item.implementation_status,
                            test_status=item.test_status,
                            spec_json=payload,
                            updated_at=now,
                        )
                    )
            db.commit()
            return len(CAPABILITY_CATALOG)
    except Exception as exc:
        _CAP_LOGGER.warning("Failed syncing topic capabilities to DB: %s", exc)
        return 0


def list_capabilities_summary() -> Dict[str, Any]:
    counts: Dict[str, int] = {}
    for item in CAPABILITY_CATALOG:
        counts[item.implementation_status] = counts.get(item.implementation_status, 0) + 1
    modules_covered = sorted({item.module_number for item in CAPABILITY_CATALOG})
    return {
        "total_capability_records": len(CAPABILITY_CATALOG),
        "modules_covered": modules_covered,
        "status_counts": counts,
    }
