export type Point3D = [number, number, number];
export type Point2D = [number, number];

export type EDTopic =
  | "intro"
  | "scales"
  | "conics"
  | "curves"
  | "points"
  | "lines"
  | "planes"
  | "solids"
  | "sections"
  | "development"
  | "isometric_orthographic"
  | "oblique_auxiliary"
  | "intersections"
  | "mechanisms_gears";

export type ProjectionConvention = "first_angle" | "third_angle";

export interface GeometryPoint {
  id: string;
  label: string;
  position: Point3D;
  color: string;
  radius: number;
  step: number;
  role: "object" | "projection_fv" | "projection_tv" | "projection_sv" | "auxiliary" | "trace";
}

export interface GeometryLine {
  id: string;
  start: Point3D;
  end: Point3D;
  color: string;
  line_type: "solid" | "dashed" | "dash_dot" | "projector" | "construction" | "locus" | "section_plane";
  thickness: number;
  label?: string | null;
  step: number;
}

export interface GeometryPolygon {
  id: string;
  vertices: Point3D[];
  color: string;
  opacity: number;
  wireframe: boolean;
  hatched: boolean;
  label?: string | null;
  step: number;
}

export interface GeometrySolid {
  id: string;
  solid_type: string;
  vertices: Point3D[];
  faces: number[][];
  edges: number[][];
  hidden_edges: number[][];
  axis_start?: Point3D | null;
  axis_end?: Point3D | null;
  color: string;
  opacity: number;
  step: number;
}

export interface GeometryDimension {
  id: string;
  start: Point3D;
  end: Point3D;
  label: string;
  value_mm: number;
  offset_dir: Point3D;
  offset_dist: number;
  color: string;
  step: number;
}

export interface GeometryAngle {
  id: string;
  vertex: Point3D;
  arm1_dir: Point3D;
  arm2_dir: Point3D;
  radius: number;
  angle_deg: number;
  label: string;
  color: string;
  step: number;
}

export interface GeometryLabel {
  id: string;
  text: string;
  position: Point3D;
  color: string;
  size: number;
  step: number;
}

export interface Projection2DElement {
  kind: "line" | "circle" | "polygon" | "point" | "dimension" | "angle" | "text" | "hatch_polygon" | "callout";
  view: "front" | "top" | "side" | "true_shape" | "development";
  data: Record<string, unknown>;
  step: number;
}

export interface ConstructionStep {
  step: number;
  title: string;
  description: string;
  formula?: string | null;
  why_required?: string | null;
  principle?: string | null;
  common_mistake?: string | null;
  action_label?: string | null;
  length_mm?: string | null;
  angle_deg?: string | null;
  from_point?: string | null;
  to_point?: string | null;
}

export interface CalculationResult {
  label: string;
  value: string;
  unit: string;
  formula?: string | null;
}

export interface AtomicConstructionStep {
  frame: number;
  macro_step: number;
  operation_type: string;
  title: string;
  description: string;
  action_label: string;
  current_point?: string | null;
  current_line?: string | null;
  length_mm?: string | null;
  angle_deg?: string | null;
  formula?: string | null;
  points_involved?: string[];
  dimensions?: string | null;
  angle?: string | null;
  construction_method?: string | null;
  verification?: string | null;
  expected_result?: string | null;
  target_element_indices: number[];
  target_point_ids: string[];
  target_line_ids: string[];
  target_polygon_ids: string[];
  target_solid_ids: string[];
  target_dimension_ids: string[];
  target_angle_ids: string[];
  target_label_ids: string[];
}

export interface ConstructionDefinition {
  topic: string;
  method: string;
  title: string;
  total_frames: number;
  macro_steps: number;
  default_speed: number;
  point_labels: string[];
  parameters: Record<string, unknown>;
}

export interface ConstructionTimeline {
  definition: ConstructionDefinition;
  events: AtomicConstructionStep[];
}

export interface GeometrySolution {
  topic: EDTopic;
  title: string;
  method?: string | null;
  instruments?: string[];
  projection_convention: ProjectionConvention;
  bounds_mm: number;
  points: GeometryPoint[];
  lines: GeometryLine[];
  polygons: GeometryPolygon[];
  solids: GeometrySolid[];
  dimensions: GeometryDimension[];
  angles: GeometryAngle[];
  labels: GeometryLabel[];
  projections_2d: Projection2DElement[];
  steps: ConstructionStep[];
  calculations: CalculationResult[];
  timeline?: ConstructionTimeline | null;
  explanation: {
    interpretation?: string;
    given?: string;
    required?: string;
    method?: string;
    concept?: string;
    intermediate_points?: string;
    dimensions_labels?: string;
    verification?: string;
    common_mistake?: string;
    exam_answer?: string;
    parameter_provenance?: Record<string, ParameterProvenanceItem>;
    animation_3d?: Record<string, unknown>;
    assumptions?: string;
    verification_report?: {
      status: string;
      checks_passed: number;
      checks_total: number;
      max_error_mm: number;
      laws_verified?: string[];
      audit_checklist?: Record<string, boolean>;
      duplicate_point_labels?: string[];
      error_checking_report?: {
        loop_stages: string[];
        iterations: number;
        detected_errors: string[];
        auto_corrections: { issue: string; cause: string; correction: string }[];
        remaining_errors: string[];
        section1_pillars_verified: string[];
        final_status: string;
      };
      final_verification_report?: {
        status: "VERIFIED" | "WARNING" | "ERROR";
        construction_name: string;
        given_dimensions: string[];
        calculated_dimensions: string[];
        construction_divisions: number | string;
        starting_position?: { label: string; view: string; x: number; y: number } | null;
        ending_position?: { label: string; view: string; x: number; y: number } | null;
        important_point_coordinates?: { label: string; view: string; x: number; y: number }[];
        tangent_normal_verification: string;
        projection_convention: string;
        error_detection_report?: Record<string, unknown>;
      };
    };
    course_references?: CourseReferencesInfo;
  };
  validated: boolean;
  warnings: string[];
}

export interface CourseMethodMatch {
  code: string;
  title: string;
  implementation_status: string;
}

export interface PlaylistVideoItem {
  index: number;
  video_id: string;
  title: string;
  url: string;
  duration: string;
  main_topic?: string;
  subtopics?: string[];
  implementation_status: string;
  transcript_status: string;
  visual_analysis_status: string;
  notes_text?: string;
  has_user_transcript?: boolean;
}

export interface CourseReferencesInfo {
  matched_methods?: CourseMethodMatch[];
  matched_videos?: PlaylistVideoItem[];
  cycloid_course_record?: Record<string, unknown> | null;
  study_honesty_notice?: string;
}

export interface ParameterProvenanceItem {
  value: unknown;
  unit?: string | null;
  source: "user" | "default" | "derived";
  is_assumed: boolean;
  reason: string;
}

export interface InterpretationResult {
  extracted_text: string;
  topic?: EDTopic | null;
  detected_construction?: string | null;
  parameters: Record<string, unknown>;
  confidence: number;
  confidence_tier?: "high" | "medium" | "low";
  clarification_needed: boolean;
  clarification_question?: string | null;
  missing_fields: string[];
  understanding?: Record<string, unknown> | null;
  parameter_provenance?: Record<string, ParameterProvenanceItem>;
  assumed_notes?: string[];
  provider: string;
}

export interface ViewportVisibility {
  hp: boolean;
  vp: boolean;
  xy: boolean;
  dimensions: boolean;
  labels: boolean;
  projectors: boolean;
  hiddenEdges: boolean;
  axes: boolean;
}
