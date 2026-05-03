export enum PanelType {
  TIMESERIES = 'timeseries',
  STAT = 'stat',
  GAUGE = 'gauge',
  TABLE = 'table',
  PIECHART = 'piechart',
  BARCHART = 'barchart',
}

export interface PanelPosition {
  x: number;
  y: number;
  w: number;
  h: number;
}

export interface PanelTarget {
  ref_id: string;
  datasource_id?: string;
  query: string;
  format: string;
}

export interface Panel {
  id: string;
  title: string;
  type: PanelType;
  position: PanelPosition;
  targets: PanelTarget[];
  options: Record<string, unknown>;
  field_config: Record<string, unknown>;
}

export interface Dashboard {
  id?: string;
  uid?: string;
  title: string;
  description: string;
  tags: string[];
  timezone: string;
  panels: Panel[];
  template_variables: Record<string, unknown>;
  created_at?: string;
  updated_at?: string;
  version: number;
}

export interface DashboardCreate {
  title: string;
  description?: string;
  tags?: string[];
  panels?: Panel[];
}

export interface DashboardUpdate {
  title?: string;
  description?: string;
  tags?: string[];
  panels?: Panel[];
}
