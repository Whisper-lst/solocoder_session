import { format, addDays, startOfMonth, endOfMonth, eachDayOfInterval, getDay, isSameDay, parseISO, startOfDay } from 'date-fns';
import { DayOfWeek, TimeSlot } from '../types';

export const WEEK_DAYS: DayOfWeek[] = [
  { day: 0, name: '周日', available: false, startTime: '09:00', endTime: '17:00' },
  { day: 1, name: '周一', available: true, startTime: '09:00', endTime: '17:00' },
  { day: 2, name: '周二', available: true, startTime: '09:00', endTime: '17:00' },
  { day: 3, name: '周三', available: true, startTime: '09:00', endTime: '17:00' },
  { day: 4, name: '周四', available: true, startTime: '09:00', endTime: '17:00' },
  { day: 5, name: '周五', available: true, startTime: '09:00', endTime: '17:00' },
  { day: 6, name: '周六', available: false, startTime: '09:00', endTime: '17:00' }
];

export function formatDate(date: Date, formatString: string = 'yyyy-MM-dd'): string {
  return format(date, formatString);
}

export function getDaysInMonth(date: Date): Date[] {
  const start = startOfMonth(date);
  const end = endOfMonth(date);
  return eachDayOfInterval({ start, end });
}

export function getCalendarDays(date: Date): { date: Date; isCurrentMonth: boolean }[] {
  const monthStart = startOfMonth(date);
  const monthEnd = endOfMonth(date);
  const startDay = getDay(monthStart);
  
  const days: { date: Date; isCurrentMonth: boolean }[] = [];
  
  // Add days from previous month
  for (let i = startDay - 1; i >= 0; i--) {
    days.push({
      date: addDays(monthStart, -i - 1),
      isCurrentMonth: false
    });
  }
  
  // Add days from current month
  const monthDays = getDaysInMonth(date);
  monthDays.forEach(day => {
    days.push({
      date: day,
      isCurrentMonth: true
    });
  });
  
  // Add days from next month to complete the grid
  const remainingDays = 42 - days.length;
  for (let i = 1; i <= remainingDays; i++) {
    days.push({
      date: addDays(monthEnd, i),
      isCurrentMonth: false
    });
  }
  
  return days;
}

export function generateTimeSlots(startTime: string, endTime: string, duration: number): TimeSlot[] {
  const slots: TimeSlot[] = [];
  
  const [startHour, startMinute] = startTime.split(':').map(Number);
  const [endHour, endMinute] = endTime.split(':').map(Number);
  
  let currentTime = startHour * 60 + startMinute;
  const endTimeInMinutes = endHour * 60 + endMinute;
  
  while (currentTime + duration <= endTimeInMinutes) {
    const startHours = Math.floor(currentTime / 60);
    const startMins = currentTime % 60;
    const endHours = Math.floor((currentTime + duration) / 60);
    const endMins = (currentTime + duration) % 60;
    
    const start = `${String(startHours).padStart(2, '0')}:${String(startMins).padStart(2, '0')}`;
    const end = `${String(endHours).padStart(2, '0')}:${String(endMins).padStart(2, '0')}`;
    
    slots.push({
      startTime: start,
      endTime: end,
      available: true
    });
    
    currentTime += duration;
  }
  
  return slots;
}

export function isDateAvailable(date: string, excludedDates: string[]): boolean {
  const dateObj = parseISO(date);
  const dateOnly = startOfDay(dateObj);
  
  return !excludedDates.some(excluded => {
    const excludedObj = parseISO(excluded);
    return isSameDay(dateOnly, startOfDay(excludedObj));
  });
}

export function createShareLink(slug: string, scheduleId: string): string {
  return `https://schedule-platform.com/${encodeURIComponent(slug)}/${encodeURIComponent(scheduleId)}`;
}

export function generateUniqueId(): string {
  return Date.now().toString(36) + Math.random().toString(36).substring(2);
}
