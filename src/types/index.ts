export interface DayOfWeek {
  day: number;
  name: string;
  available: boolean;
  startTime: string;
  endTime: string;
}

export interface TimeSlot {
  startTime: string;
  endTime: string;
  available: boolean;
}

export interface ExcludedDate {
  date: string;
  reason: string;
}

export interface Schedule {
  id: string;
  name: string;
  description: string;
  duration: number;
  daysOfWeek: DayOfWeek[];
  excludedDates: ExcludedDate[];
  timeZone: string;
  createdAt: Date;
  updatedAt: Date;
}

export interface Booking {
  id: string;
  scheduleId: string;
  date: string;
  startTime: string;
  endTime: string;
  guestName: string;
  guestEmail: string;
  notes?: string;
  createdAt: Date;
}

export interface Integration {
  id: string;
  name: string;
  type: 'calendar' | 'video' | 'communication' | 'other';
  icon: string;
  connected: boolean;
  connectedAt?: Date;
}

export interface UserProfile {
  id: string;
  name: string;
  email: string;
  avatar?: string;
  timeZone: string;
  slug: string;
  createdAt: Date;
}
