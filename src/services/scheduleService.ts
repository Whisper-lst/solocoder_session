import { Schedule, Booking, DayOfWeek, ExcludedDate, Integration, UserProfile } from '../types';
import { generateUniqueId, generateTimeSlots, isDateAvailable, createShareLink } from '../utils/dateUtils';

export class ScheduleService {
  private schedules: Schedule[] = [];
  private bookings: Booking[] = [];
  private integrations: Integration[] = [];
  private userProfile: UserProfile | null = null;

  constructor() {
    this.loadFromLocalStorage();
  }

  private loadFromLocalStorage(): void {
    try {
      const schedulesData = localStorage.getItem('schedules');
      const bookingsData = localStorage.getItem('bookings');
      const integrationsData = localStorage.getItem('integrations');
      const profileData = localStorage.getItem('userProfile');

      if (schedulesData) {
        this.schedules = JSON.parse(schedulesData).map((s: any) => ({
          ...s,
          createdAt: new Date(s.createdAt),
          updatedAt: new Date(s.updatedAt)
        }));
      }

      if (bookingsData) {
        this.bookings = JSON.parse(bookingsData).map((b: any) => ({
          ...b,
          createdAt: new Date(b.createdAt)
        }));
      }

      if (integrationsData) {
        this.integrations = JSON.parse(integrationsData).map((i: any) => ({
          ...i,
          connectedAt: i.connectedAt ? new Date(i.connectedAt) : undefined
        }));
      }

      if (profileData) {
        this.userProfile = {
          ...JSON.parse(profileData),
          createdAt: new Date(JSON.parse(profileData).createdAt)
        };
      }
    } catch (error) {
      console.error('Error loading from localStorage:', error);
    }
  }

  private saveToLocalStorage(): void {
    try {
      localStorage.setItem('schedules', JSON.stringify(this.schedules));
      localStorage.setItem('bookings', JSON.stringify(this.bookings));
      localStorage.setItem('integrations', JSON.stringify(this.integrations));
      if (this.userProfile) {
        localStorage.setItem('userProfile', JSON.stringify(this.userProfile));
      }
    } catch (error) {
      console.error('Error saving to localStorage:', error);
    }
  }

  public initializeUserProfile(name: string, email: string, slug: string): UserProfile {
    this.userProfile = {
      id: generateUniqueId(),
      name,
      email,
      timeZone: Intl.DateTimeFormat().resolvedOptions().timeZone,
      slug,
      createdAt: new Date()
    };
    this.saveToLocalStorage();
    return this.userProfile;
  }

  public getUserProfile(): UserProfile | null {
    return this.userProfile;
  }

  public createSchedule(
    name: string,
    description: string,
    duration: number,
    daysOfWeek: DayOfWeek[],
    excludedDates: ExcludedDate[] = []
  ): Schedule {
    const schedule: Schedule = {
      id: generateUniqueId(),
      name,
      description,
      duration,
      daysOfWeek,
      excludedDates,
      timeZone: this.userProfile?.timeZone || Intl.DateTimeFormat().resolvedOptions().timeZone,
      createdAt: new Date(),
      updatedAt: new Date()
    };

    this.schedules.push(schedule);
    this.saveToLocalStorage();
    return schedule;
  }

  public getSchedules(): Schedule[] {
    return this.schedules;
  }

  public getScheduleById(id: string): Schedule | undefined {
    return this.schedules.find(s => s.id === id);
  }

  public updateSchedule(id: string, updates: Partial<Schedule>): Schedule | null {
    const index = this.schedules.findIndex(s => s.id === id);
    if (index === -1) return null;

    this.schedules[index] = {
      ...this.schedules[index],
      ...updates,
      updatedAt: new Date()
    };

    this.saveToLocalStorage();
    return this.schedules[index];
  }

  public deleteSchedule(id: string): boolean {
    const index = this.schedules.findIndex(s => s.id === id);
    if (index === -1) return false;

    this.schedules.splice(index, 1);
    this.saveToLocalStorage();
    return true;
  }

  public getAvailableTimeSlots(scheduleId: string, date: string): { startTime: string; endTime: string }[] {
    const schedule = this.getScheduleById(scheduleId);
    if (!schedule) return [];

    const dateObj = new Date(date);
    const dayOfWeek = dateObj.getDay();

    const dayConfig = schedule.daysOfWeek.find(d => d.day === dayOfWeek);
    if (!dayConfig || !dayConfig.available) return [];

    const excludedDateStrings = schedule.excludedDates.map(d => d.date);
    if (!isDateAvailable(date, excludedDateStrings)) return [];

    const allSlots = generateTimeSlots(dayConfig.startTime, dayConfig.endTime, schedule.duration);
    
    const bookedSlots = this.bookings.filter(
      b => b.scheduleId === scheduleId && b.date === date
    ).map(b => b.startTime);

    return allSlots
      .filter(slot => !bookedSlots.includes(slot.startTime))
      .map(slot => ({
        startTime: slot.startTime,
        endTime: slot.endTime
      }));
  }

  public createBooking(
    scheduleId: string,
    date: string,
    startTime: string,
    endTime: string,
    guestName: string,
    guestEmail: string,
    notes?: string
  ): Booking | null {
    const schedule = this.getScheduleById(scheduleId);
    if (!schedule) return null;

    const availableSlots = this.getAvailableTimeSlots(scheduleId, date);
    const isAvailable = availableSlots.some(
      slot => slot.startTime === startTime && slot.endTime === endTime
    );

    if (!isAvailable) return null;

    const booking: Booking = {
      id: generateUniqueId(),
      scheduleId,
      date,
      startTime,
      endTime,
      guestName,
      guestEmail,
      notes,
      createdAt: new Date()
    };

    this.bookings.push(booking);
    this.saveToLocalStorage();
    return booking;
  }

  public getBookings(): Booking[] {
    return this.bookings;
  }

  public getBookingsByScheduleId(scheduleId: string): Booking[] {
    return this.bookings.filter(b => b.scheduleId === scheduleId);
  }

  public generateShareLink(scheduleId: string): string {
    if (!this.userProfile) {
      return `https://schedule-platform.com/schedule/${encodeURIComponent(scheduleId)}`;
    }
    return createShareLink(this.userProfile.slug, scheduleId);
  }

  public initializeIntegrations(): void {
    if (this.integrations.length > 0) return;

    this.integrations = [
      { id: generateUniqueId(), name: 'Google 日历', type: 'calendar', icon: 'google-calendar', connected: false },
      { id: generateUniqueId(), name: 'Microsoft Outlook', type: 'calendar', icon: 'outlook', connected: false },
      { id: generateUniqueId(), name: 'Zoom', type: 'video', icon: 'zoom', connected: false },
      { id: generateUniqueId(), name: 'Microsoft Teams', type: 'video', icon: 'teams', connected: false },
      { id: generateUniqueId(), name: 'Slack', type: 'communication', icon: 'slack', connected: false },
      { id: generateUniqueId(), name: 'Gmail', type: 'communication', icon: 'gmail', connected: false }
    ];

    this.saveToLocalStorage();
  }

  public getIntegrations(): Integration[] {
    return this.integrations;
  }

  public connectIntegration(id: string): Integration | null {
    const index = this.integrations.findIndex(i => i.id === id);
    if (index === -1) return null;

    this.integrations[index] = {
      ...this.integrations[index],
      connected: true,
      connectedAt: new Date()
    };

    this.saveToLocalStorage();
    return this.integrations[index];
  }

  public disconnectIntegration(id: string): Integration | null {
    const index = this.integrations.findIndex(i => i.id === id);
    if (index === -1) return null;

    this.integrations[index] = {
      ...this.integrations[index],
      connected: false,
      connectedAt: undefined
    };

    this.saveToLocalStorage();
    return this.integrations[index];
  }
}

export const scheduleService = new ScheduleService();
