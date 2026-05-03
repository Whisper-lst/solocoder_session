export interface DataPoint {
  timestamp: string;
  value: number;
}

export interface TimeSeries {
  name: string;
  labels: Record<string, string>;
  values: DataPoint[];
}

export interface QueryResult {
  success: boolean;
  data: TimeSeries[];
  error?: string;
}

export interface LogLine {
  timestamp: string;
  message: string;
  labels: Record<string, string>;
}

export interface LogQueryResult {
  success: boolean;
  logs: LogLine[];
  error?: string;
}

export enum DataSourceType {
  PROMETHEUS = 'prometheus',
  LOKI = 'loki',
  ELASTICSEARCH = 'elasticsearch',
  INFLUXDB = 'influxdb',
  POSTGRES = 'postgres',
}

export interface DataSourceConfig {
  id?: string;
  name: string;
  type: DataSourceType;
  url: string;
  access: string;
  basic_auth: boolean;
  basic_auth_user?: string;
  basic_auth_password?: string;
  json_data: Record<string, unknown>;
  is_default: boolean;
}

export interface QueryRequest {
  datasource_id: string;
  query: string;
  start_time?: string;
  end_time?: string;
  step?: string;
  max_data_points?: number;
}
