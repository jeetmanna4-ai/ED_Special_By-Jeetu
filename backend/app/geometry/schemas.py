"""
Unified Pydantic schemas for the ED 3D Lab Mathematical Geometry Engine.
All 3D coordinates use the Engineering Drawing standard:
  X: along XY reference line
  Y: distance relative to VP (+Y = in front of VP, -Y = behind VP)
  Z: height relative to HP (+Z = above HP, -Z = below HP)
"""

from typing import List, Literal, Optional, Dict, Any, Union
from pydantic import BaseModel, Field


Point3D = List[float]  # [x, y, z]
Point2D = List[float]  # [u, v]


class GeometryPoint(BaseModel):
    id: str
    label: str
    position: Point3D
    color: str = "#38bdf8"
    radius: float = 1.8
    step: int = 1
    role: Literal["object", "projection_fv", "projection_tv", "projection_sv", "auxiliary", "trace"] = "object"


class GeometryLine(BaseModel):
    id: str
    start: Point3D
    end: Point3D
    color: str = "#f8fafc"
    line_type: Literal["solid", "dashed", "dash_dot", "projector", "construction", "locus", "section_plane"] = "solid"
    thickness: float = 2.0
    label: Optional[str] = None
    step: int = 1


class GeometryPolygon(BaseModel):
    id: str
    vertices: List[Point3D]
    color: str = "#38bdf8"
    opacity: float = 0.28
    wireframe: bool = False
    hatched: bool = False
    label: Optional[str] = None
    step: int = 1


class GeometrySolid(BaseModel):
    id: str
    solid_type: str
    vertices: List[Point3D]
    faces: List[List[int]]  # indices into vertices
    edges: List[List[int]]  # pairs of indices into vertices
    hidden_edges: List[List[int]] = Field(default_factory=list)
    axis_start: Optional[Point3D] = None
    axis_end: Optional[Point3D] = None
    color: str = "#0ea5e9"
    opacity: float = 0.35
    step: int = 1


class GeometryDimension(BaseModel):
    id: str
    start: Point3D
    end: Point3D
    label: str
    value_mm: float
    offset_dir: Point3D = Field(default_factory=lambda: [0.0, 0.0, 1.0])
    offset_dist: float = 8.0
    color: str = "#fbbf24"
    step: int = 1


class GeometryAngle(BaseModel):
    id: str
    vertex: Point3D
    arm1_dir: Point3D
    arm2_dir: Point3D
    radius: float = 14.0
    angle_deg: float
    label: str
    color: str = "#a78bfa"
    step: int = 1


class GeometryLabel(BaseModel):
    id: str
    text: str
    position: Point3D
    color: str = "#e2e8f0"
    size: float = 1.0
    step: int = 1


class Projection2DElement(BaseModel):
    kind: Literal["line", "circle", "polygon", "point", "dimension", "angle", "text", "hatch_polygon", "callout"]
    view: Literal["front", "top", "side", "true_shape", "development"]
    data: Dict[str, Any]
    step: int = 1


class ConstructionStep(BaseModel):
    step: int
    title: str
    description: str
    formula: Optional[str] = None
    why_required: Optional[str] = None
    principle: Optional[str] = None
    common_mistake: Optional[str] = None
    action_label: Optional[str] = None
    length_mm: Optional[str] = None
    angle_deg: Optional[str] = None
    from_point: Optional[str] = None
    to_point: Optional[str] = None


class CalculationResult(BaseModel):
    label: str
    value: str
    unit: str = "mm"
    formula: Optional[str] = None


class ConstructionPoint(BaseModel):
    id: str
    label: str
    position_2d: Point2D
    view: str = "front"
    step_index: int = 1


class ConstructionLine(BaseModel):
    id: str
    start_2d: Point2D
    end_2d: Point2D
    style: str = "solid"
    view: str = "front"
    length_mm: float = 0.0
    angle_deg: float = 0.0
    step_index: int = 1


class ConstructionLabel(BaseModel):
    text: str
    position_2d: Point2D
    view: str = "front"
    color: str = "#0F172A"
    step_index: int = 1


class ConstructionDimension(BaseModel):
    label: str
    start_2d: Point2D
    end_2d: Point2D
    view: str = "front"
    step_index: int = 1


class AtomicConstructionStep(BaseModel):
    frame: int
    macro_step: int
    operation_type: Literal[
        "draw_line",
        "draw_circle",
        "mark_point",
        "label_division",
        "draw_projection",
        "mark_intersection",
        "draw_arc",
        "draw_curve_segment",
        "draw_tangent",
        "draw_normal",
        "draw_polygon",
        "show_solid",
        "draw_dimension",
        "apply_hatching",
        "complete_drawing",
    ]
    title: str
    description: str
    action_label: str
    current_point: Optional[str] = None
    current_line: Optional[str] = None
    length_mm: Optional[str] = None
    angle_deg: Optional[str] = None
    formula: Optional[str] = None
    points_involved: List[str] = Field(default_factory=list)
    dimensions: Optional[str] = None
    angle: Optional[str] = None
    construction_method: Optional[str] = None
    verification: Optional[str] = None
    expected_result: Optional[str] = None
    target_element_indices: List[int] = Field(default_factory=list)
    target_point_ids: List[str] = Field(default_factory=list)
    target_line_ids: List[str] = Field(default_factory=list)
    target_polygon_ids: List[str] = Field(default_factory=list)
    target_solid_ids: List[str] = Field(default_factory=list)
    target_dimension_ids: List[str] = Field(default_factory=list)
    target_angle_ids: List[str] = Field(default_factory=list)
    target_label_ids: List[str] = Field(default_factory=list)


class ConstructionDefinition(BaseModel):
    topic: str
    method: str = ""
    title: str
    total_frames: int
    macro_steps: int
    default_speed: float = 0.5
    point_labels: List[str] = Field(default_factory=list)
    parameters: Dict[str, Any] = Field(default_factory=dict)


class ConstructionTimeline(BaseModel):
    definition: ConstructionDefinition
    events: List[AtomicConstructionStep] = Field(default_factory=list)


class GeometrySolution(BaseModel):
    topic: Literal[
        "intro",
        "scales",
        "conics",
        "curves",
        "points",
        "lines",
        "planes",
        "solids",
        "sections",
        "development",
        "isometric_orthographic",
        "oblique_auxiliary",
        "intersections",
        "mechanisms_gears",
    ]
    title: str
    method: Optional[str] = None
    instruments: List[str] = Field(default_factory=list)
    projection_convention: Literal["first_angle", "third_angle"] = "first_angle"
    bounds_mm: float = 120.0
    points: List[GeometryPoint] = Field(default_factory=list)
    lines: List[GeometryLine] = Field(default_factory=list)
    polygons: List[GeometryPolygon] = Field(default_factory=list)
    solids: List[GeometrySolid] = Field(default_factory=list)
    dimensions: List[GeometryDimension] = Field(default_factory=list)
    angles: List[GeometryAngle] = Field(default_factory=list)
    labels: List[GeometryLabel] = Field(default_factory=list)
    projections_2d: List[Projection2DElement] = Field(default_factory=list)
    steps: List[ConstructionStep] = Field(default_factory=list)
    calculations: List[CalculationResult] = Field(default_factory=list)
    timeline: Optional[ConstructionTimeline] = None
    explanation: Dict[str, Any] = Field(default_factory=dict)
    validated: bool = True
    warnings: List[str] = Field(default_factory=list)
