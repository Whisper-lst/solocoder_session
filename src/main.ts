import { Schedule, DayOfWeek } from './types';
import { WEEK_DAYS } from './utils/dateUtils';
import { scheduleService } from './services/scheduleService';

class App {

  constructor() {
    this.init();
  }

  private init(): void {
    scheduleService.initializeIntegrations();
    this.setupEventListeners();
    this.render();
  }

  private setupEventListeners(): void {
    const startBtn = document.getElementById('start-btn');
    if (startBtn) {
      startBtn.addEventListener('click', () => this.showSetupModal());
    }

    document.addEventListener('click', (e) => {
      const target = e.target as HTMLElement;
      if (target.classList.contains('nav-link')) {
        e.preventDefault();
        const href = target.getAttribute('href');
        if (href && href.startsWith('#')) {
          const section = document.querySelector(href);
          if (section) {
            section.scrollIntoView({ behavior: 'smooth' });
          }
        }
      }
    });
  }

  private render(): void {
    this.renderSchedulesList();
    this.renderIntegrationsList();
  }

  private validateEmail(email: string): boolean {
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    return emailRegex.test(email);
  }

  private validateSlug(slug: string): boolean {
    const slugRegex = /^[a-zA-Z0-9_-]+$/;
    return slugRegex.test(slug);
  }

  private validateTimeRange(startTime: string, endTime: string): boolean {
    if (!startTime || !endTime) return false;
    const [startHour, startMin] = startTime.split(':').map(Number);
    const [endHour, endMin] = endTime.split(':').map(Number);
    const startTotal = startHour * 60 + startMin;
    const endTotal = endHour * 60 + endMin;
    return startTotal < endTotal;
  }

  private showError(formGroup: HTMLElement, message: string): void {
    formGroup.classList.add('has-error');
    formGroup.classList.remove('has-success');
    
    let errorElement = formGroup.querySelector('.form-error') as HTMLElement;
    if (!errorElement) {
      errorElement = document.createElement('div');
      errorElement.className = 'form-error';
      formGroup.appendChild(errorElement);
    }
    errorElement.textContent = message;
  }

  private showSuccess(formGroup: HTMLElement, message?: string): void {
    formGroup.classList.remove('has-error');
    formGroup.classList.add('has-success');
    
    const errorElement = formGroup.querySelector('.form-error');
    if (errorElement) {
      errorElement.remove();
    }

    if (message) {
      let successElement = formGroup.querySelector('.form-success') as HTMLElement;
      if (!successElement) {
        successElement = document.createElement('div');
        successElement.className = 'form-success';
        formGroup.appendChild(successElement);
      }
      successElement.textContent = message;
    }
  }

  private clearValidation(formGroup: HTMLElement): void {
    formGroup.classList.remove('has-error', 'has-success');
    const errorElement = formGroup.querySelector('.form-error');
    const successElement = formGroup.querySelector('.form-success');
    if (errorElement) errorElement.remove();
    if (successElement) successElement.remove();
  }

  private showSetupModal(): void {
    const modal = this.createModal('设置您的日程安排平台');
    const content = modal.querySelector('.modal-content') as HTMLElement;

    content.innerHTML += `
      <div class="setup-form">
        <h3 class="modal-title">欢迎使用日程安排平台</h3>
        <p class="modal-description">请填写以下信息开始使用</p>
        
        <div class="form-group" id="name-group">
          <label class="form-label" for="user-name">您的姓名<span class="form-required">*</span></label>
          <input type="text" id="user-name" class="form-input" placeholder="请输入您的姓名">
          <p class="form-hint">至少 2 个字符</p>
        </div>
        
        <div class="form-group" id="email-group">
          <label class="form-label" for="user-email">电子邮箱<span class="form-required">*</span></label>
          <input type="email" id="user-email" class="form-input" placeholder="请输入您的邮箱">
          <p class="form-hint">例如：example@email.com</p>
        </div>
        
        <div class="form-group" id="slug-group">
          <label class="form-label" for="user-slug">个性化链接</label>
          <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem;">
            <span style="color: #6b7280; white-space: nowrap;">schedule-platform.com/</span>
            <input type="text" id="user-slug" class="form-input" style="flex: 1;" placeholder="your-name">
          </div>
          <p class="form-hint">只能包含字母、数字、连字符(-)和下划线(_)</p>
        </div>
        
        <div style="display: flex; gap: 1rem; margin-top: 2rem;">
          <button id="cancel-setup" class="btn btn-secondary" style="flex: 1;">取消</button>
          <button id="save-profile" class="btn btn-primary" style="flex: 1;">继续</button>
        </div>
      </div>
    `;

    const nameInput = document.getElementById('user-name') as HTMLInputElement;
    const emailInput = document.getElementById('user-email') as HTMLInputElement;
    const slugInput = document.getElementById('user-slug') as HTMLInputElement;
    const nameGroup = document.getElementById('name-group') as HTMLElement;
    const emailGroup = document.getElementById('email-group') as HTMLElement;
    const slugGroup = document.getElementById('slug-group') as HTMLElement;

    nameInput.addEventListener('input', () => {
      if (nameInput.value.trim().length >= 2) {
        this.showSuccess(nameGroup);
      } else {
        this.clearValidation(nameGroup);
      }
    });

    emailInput.addEventListener('input', () => {
      if (this.validateEmail(emailInput.value.trim())) {
        this.showSuccess(emailGroup);
      } else {
        this.clearValidation(emailGroup);
      }
    });

    slugInput.addEventListener('input', () => {
      const value = slugInput.value.trim();
      if (!value || this.validateSlug(value)) {
        this.showSuccess(slugGroup);
      } else {
        this.showError(slugGroup, '链接只能包含字母、数字、连字符(-)和下划线(_)');
      }
    });

    const cancelBtn = content.querySelector('#cancel-setup') as HTMLButtonElement;
    const saveBtn = content.querySelector('#save-profile') as HTMLButtonElement;

    cancelBtn.addEventListener('click', () => this.closeModal(modal));
    saveBtn.addEventListener('click', () => {
      const name = nameInput.value.trim();
      const email = emailInput.value.trim();
      let slug = slugInput.value.trim();

      let isValid = true;

      if (name.length < 2) {
        this.showError(nameGroup, '姓名至少需要 2 个字符');
        isValid = false;
      } else {
        this.showSuccess(nameGroup);
      }

      if (!this.validateEmail(email)) {
        this.showError(emailGroup, '请输入有效的邮箱地址');
        isValid = false;
      } else {
        this.showSuccess(emailGroup);
      }

      if (slug && !this.validateSlug(slug)) {
        this.showError(slugGroup, '链接只能包含字母、数字、连字符(-)和下划线(_)');
        isValid = false;
      } else if (slug) {
        this.showSuccess(slugGroup);
      }

      if (!isValid) return;

      if (!slug) {
        slug = name.toLowerCase().replace(/\s+/g, '-').replace(/[^a-zA-Z0-9_-]/g, '');
      }

      scheduleService.initializeUserProfile(name, email, slug);
      this.closeModal(modal);
      this.showCreateScheduleModal();
    });

    modal.classList.add('active');
  }

  private showCreateScheduleModal(scheduleToEdit?: Schedule): void {
    const isEdit = !!scheduleToEdit;
    const modal = this.createModal(isEdit ? '编辑日程安排' : '创建新的日程安排');
    const content = modal.querySelector('.modal-content') as HTMLElement;

    const daysConfig = scheduleToEdit ? scheduleToEdit.daysOfWeek : WEEK_DAYS;

    content.innerHTML += `
      <div class="schedule-form">
        <h3 class="modal-title">${isEdit ? '编辑日程安排' : '创建新的日程安排'}</h3>
        
        <div class="form-group" id="schedule-name-group">
          <label class="form-label" for="schedule-name">日程名称<span class="form-required">*</span></label>
          <input type="text" id="schedule-name" class="form-input" placeholder="例如：30分钟会议" value="${scheduleToEdit?.name || ''}">
          <p class="form-hint">请输入日程名称</p>
        </div>
        
        <div class="form-group" id="schedule-description-group">
          <label class="form-label" for="schedule-description">描述</label>
          <textarea id="schedule-description" class="form-input" rows="3" placeholder="描述这次会议的目的...">${scheduleToEdit?.description || ''}</textarea>
        </div>
        
        <div class="form-group" id="schedule-duration-group">
          <label class="form-label" for="schedule-duration">会议时长<span class="form-required">*</span></label>
          <select id="schedule-duration" class="form-select">
            <option value="15" ${scheduleToEdit?.duration === 15 ? 'selected' : ''}>15 分钟</option>
            <option value="30" ${!scheduleToEdit || scheduleToEdit?.duration === 30 ? 'selected' : ''}>30 分钟</option>
            <option value="45" ${scheduleToEdit?.duration === 45 ? 'selected' : ''}>45 分钟</option>
            <option value="60" ${scheduleToEdit?.duration === 60 ? 'selected' : ''}>60 分钟</option>
            <option value="90" ${scheduleToEdit?.duration === 90 ? 'selected' : ''}>90 分钟</option>
          </select>
        </div>
        
        <div class="form-group" id="days-group">
          <label class="form-label">可用时间<span class="form-required">*</span></label>
          <div class="days-selector">
            ${daysConfig.map(day => `
              <div class="day-item" data-day="${day.day}">
                <label class="day-label">
                  <input type="checkbox" class="day-checkbox" ${day.available ? 'checked' : ''}>
                  <span class="day-name">${day.name}</span>
                </label>
                <div class="day-time-inputs" style="display: ${day.available ? 'flex' : 'none'}; gap: 0.5rem;">
                  <input type="time" class="form-input time-input start-time" value="${day.startTime}" style="width: auto;">
                  <span>至</span>
                  <input type="time" class="form-input time-input end-time" value="${day.endTime}" style="width: auto;">
                </div>
              </div>
            `).join('')}
          </div>
          <p class="form-hint" id="days-hint" style="margin-top: 0.5rem;">至少选择一天可用时间</p>
        </div>
        
        <div style="display: flex; gap: 1rem; margin-top: 2rem;">
          <button id="cancel-schedule" class="btn btn-secondary" style="flex: 1;">取消</button>
          <button id="save-schedule" class="btn btn-primary" style="flex: 1;">${isEdit ? '保存修改' : '创建日程'}</button>
        </div>
      </div>
    `;

    const nameInput = document.getElementById('schedule-name') as HTMLInputElement;
    const nameGroup = document.getElementById('schedule-name-group') as HTMLElement;
    const daysHint = document.getElementById('days-hint') as HTMLElement;

    nameInput.addEventListener('input', () => {
      if (nameInput.value.trim().length > 0) {
        this.showSuccess(nameGroup);
      } else {
        this.clearValidation(nameGroup);
      }
    });

    const dayItems = content.querySelectorAll('.day-item');
    dayItems.forEach(item => {
      const checkbox = item.querySelector('.day-checkbox') as HTMLInputElement;
      const timeInputs = item.querySelector('.day-time-inputs') as HTMLElement;
      const startTimeInput = item.querySelector('.start-time') as HTMLInputElement;
      const endTimeInput = item.querySelector('.end-time') as HTMLInputElement;

      checkbox.addEventListener('change', () => {
        timeInputs.style.display = checkbox.checked ? 'flex' : 'none';
        const anyChecked = Array.from(content.querySelectorAll('.day-checkbox')).some(cb => (cb as HTMLInputElement).checked);
        if (anyChecked) {
          daysHint.style.color = '#10b981';
        } else {
          daysHint.style.color = '#6b7280';
        }
      });

      const validateTime = () => {
        if (checkbox.checked) {
          if (this.validateTimeRange(startTimeInput.value, endTimeInput.value)) {
            startTimeInput.style.borderColor = '#10b981';
            endTimeInput.style.borderColor = '#10b981';
          } else {
            startTimeInput.style.borderColor = '#dc2626';
            endTimeInput.style.borderColor = '#dc2626';
          }
        }
      };

      startTimeInput.addEventListener('input', validateTime);
      endTimeInput.addEventListener('input', validateTime);
    });

    const cancelBtn = content.querySelector('#cancel-schedule') as HTMLButtonElement;
    const saveBtn = content.querySelector('#save-schedule') as HTMLButtonElement;

    cancelBtn.addEventListener('click', () => this.closeModal(modal));
    saveBtn.addEventListener('click', () => {
      const name = nameInput.value.trim();
      const description = (document.getElementById('schedule-description') as HTMLInputElement).value.trim();
      const duration = parseInt((document.getElementById('schedule-duration') as HTMLSelectElement).value);

      let isValid = true;

      if (!name) {
        this.showError(nameGroup, '请输入日程名称');
        isValid = false;
      } else {
        this.showSuccess(nameGroup);
      }

      const dayItems = content.querySelectorAll('.day-item');
      const daysOfWeek: DayOfWeek[] = [];
      let hasSelectedDay = false;
      let hasInvalidTime = false;
      
      dayItems.forEach(item => {
        const checkbox = item.querySelector('.day-checkbox') as HTMLInputElement;
        const startTime = (item.querySelector('.start-time') as HTMLInputElement).value;
        const endTime = (item.querySelector('.end-time') as HTMLInputElement).value;
        const day = parseInt(item.getAttribute('data-day') || '0');
        const dayName = (item.querySelector('.day-name') as HTMLElement).textContent || '';

        if (checkbox.checked) {
          hasSelectedDay = true;
          if (!this.validateTimeRange(startTime, endTime)) {
            hasInvalidTime = true;
          }
        }

        daysOfWeek.push({
          day,
          name: dayName,
          available: checkbox.checked,
          startTime,
          endTime
        });
      });

      if (!hasSelectedDay) {
        daysHint.style.color = '#dc2626';
        daysHint.textContent = '请至少选择一天可用时间';
        isValid = false;
      }

      if (hasInvalidTime) {
        isValid = false;
      }

      if (!isValid) return;

      if (isEdit && scheduleToEdit) {
        scheduleService.updateSchedule(scheduleToEdit.id, {
          name,
          description,
          duration,
          daysOfWeek
        });
        this.closeModal(modal);
        this.showSchedulesListModal();
      } else {
        const schedule = scheduleService.createSchedule(name, description, duration, daysOfWeek);
        this.closeModal(modal);
        this.showScheduleCreatedModal(schedule);
      }
    });

    modal.classList.add('active');
  }

  private showScheduleCreatedModal(schedule: Schedule): void {
    const shareLink = scheduleService.generateShareLink(schedule.id);
    const modal = this.createModal('日程创建成功！');
    const content = modal.querySelector('.modal-content') as HTMLElement;

    content.innerHTML += `
      <div class="success-modal">
        <h3 class="modal-title">太棒了！</h3>
        <p class="modal-description">您的日程已创建成功</p>
        
        <div class="share-link-container">
          <h4 class="share-link-title">您的预订链接</h4>
          <div class="share-link">
            <input type="text" class="share-link-input" value="${shareLink}" readonly>
            <button id="copy-link" class="copy-btn">复制链接</button>
          </div>
        </div>
        
        <div style="margin-top: 2rem;">
          <h4 style="margin-bottom: 1rem;">日程详情</h4>
          <div style="background: #f9fafb; padding: 1rem; border-radius: 0.5rem;">
            <p><strong>名称：</strong>${schedule.name}</p>
            <p><strong>时长：</strong>${schedule.duration} 分钟</p>
            <p><strong>可用时间：</strong></p>
            <ul style="margin-top: 0.5rem; padding-left: 1.5rem;">
              ${schedule.daysOfWeek
                .filter(d => d.available)
                .map(d => `<li>${d.name}: ${d.startTime} - ${d.endTime}</li>`)
                .join('')}
            </ul>
          </div>
        </div>
        
        <div style="display: flex; gap: 1rem; margin-top: 2rem;">
          <button id="view-schedules" class="btn btn-secondary" style="flex: 1;">查看所有日程</button>
          <button id="close-success" class="btn btn-primary" style="flex: 1;">完成</button>
        </div>
      </div>
    `;

    const copyBtn = content.querySelector('#copy-link') as HTMLButtonElement;
    const viewBtn = content.querySelector('#view-schedules') as HTMLButtonElement;
    const closeBtn = content.querySelector('#close-success') as HTMLButtonElement;

    copyBtn.addEventListener('click', () => {
      const input = content.querySelector('.share-link-input') as HTMLInputElement;
      navigator.clipboard.writeText(input.value).then(() => {
        copyBtn.textContent = '已复制！';
        setTimeout(() => {
          copyBtn.textContent = '复制链接';
        }, 2000);
      });
    });

    viewBtn.addEventListener('click', () => {
      this.closeModal(modal);
      this.showSchedulesListModal();
    });

    closeBtn.addEventListener('click', () => {
      this.closeModal(modal);
      this.render();
    });

    modal.classList.add('active');
  }

  private showSchedulesListModal(): void {
    const schedules = scheduleService.getSchedules();
    const modal = this.createModal('我的日程');
    const content = modal.querySelector('.modal-content') as HTMLElement;

    if (schedules.length === 0) {
      content.innerHTML += `
        <div class="empty-state">
          <p>暂无日程安排</p>
          <button id="create-first-schedule" class="btn btn-primary" style="margin-top: 1rem;">创建第一个日程</button>
        </div>
      `;

      const createBtn = content.querySelector('#create-first-schedule') as HTMLButtonElement;
      createBtn.addEventListener('click', () => {
        this.closeModal(modal);
        this.showCreateScheduleModal();
      });
    } else {
      content.innerHTML += `
        <div class="schedules-list">
          ${schedules.map(schedule => {
            const shareLink = scheduleService.generateShareLink(schedule.id);
            return `
              <div class="schedule-card" data-id="${schedule.id}">
                <h3>${schedule.name}</h3>
                <p class="schedule-description">${schedule.description || '无描述'}</p>
                <p class="schedule-duration">时长: ${schedule.duration} 分钟</p>
                <div class="share-link" style="margin-top: 1rem;">
                  <input type="text" class="share-link-input schedule-link" value="${shareLink}" readonly>
                  <button class="copy-btn copy-schedule-link">复制</button>
                </div>
                <div style="display: flex; gap: 0.5rem; margin-top: 1rem; flex-wrap: wrap;">
                  <button class="btn btn-secondary view-bookings btn-sm" data-id="${schedule.id}">查看预订</button>
                  <button class="btn btn-primary edit-schedule btn-sm" data-id="${schedule.id}">编辑</button>
                  <button class="btn btn-secondary delete-schedule btn-sm" data-id="${schedule.id}" style="background-color: #ef4444; border-color: #ef4444; color: #fff;">删除</button>
                </div>
              </div>
            `;
          }).join('')}
          
          <div style="margin-top: 2rem;">
            <button id="new-schedule" class="btn btn-primary">创建新日程</button>
          </div>
        </div>
      `;

      const copyButtons = content.querySelectorAll('.copy-schedule-link');
      copyButtons.forEach(btn => {
        btn.addEventListener('click', (e) => {
          const card = (e.target as HTMLElement).closest('.schedule-card');
          const linkInput = card?.querySelector('.schedule-link') as HTMLInputElement;
          if (linkInput) {
            navigator.clipboard.writeText(linkInput.value).then(() => {
              const originalText = btn.textContent;
              btn.textContent = '已复制！';
              setTimeout(() => {
                btn.textContent = originalText;
              }, 2000);
            });
          }
        });
      });

      const viewBookingButtons = content.querySelectorAll('.view-bookings');
      viewBookingButtons.forEach(btn => {
        btn.addEventListener('click', (e) => {
          const scheduleId = (e.target as HTMLElement).getAttribute('data-id');
          if (scheduleId) {
            this.closeModal(modal);
            this.showBookingsModal(scheduleId);
          }
        });
      });

      const editButtons = content.querySelectorAll('.edit-schedule');
      editButtons.forEach(btn => {
        btn.addEventListener('click', (e) => {
          const scheduleId = (e.target as HTMLElement).getAttribute('data-id');
          if (scheduleId) {
            const schedule = scheduleService.getScheduleById(scheduleId);
            if (schedule) {
              this.closeModal(modal);
              this.showCreateScheduleModal(schedule);
            }
          }
        });
      });

      const deleteButtons = content.querySelectorAll('.delete-schedule');
      deleteButtons.forEach(btn => {
        btn.addEventListener('click', (e) => {
          const scheduleId = (e.target as HTMLElement).getAttribute('data-id');
          if (scheduleId) {
            const schedule = scheduleService.getScheduleById(scheduleId);
            if (confirm(`确定要删除日程"${schedule?.name}"吗？`)) {
              scheduleService.deleteSchedule(scheduleId);
              this.closeModal(modal);
              this.showSchedulesListModal();
            }
          }
        });
      });

      const newScheduleBtn = content.querySelector('#new-schedule') as HTMLButtonElement;
      newScheduleBtn.addEventListener('click', () => {
        this.closeModal(modal);
        this.showCreateScheduleModal();
      });
    }

    const closeBtn = content.querySelector('.modal-close');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => {
        this.closeModal(modal);
        this.render();
      });
    }

    modal.classList.add('active');
  }

  private showBookingsModal(scheduleId: string): void {
    const schedule = scheduleService.getScheduleById(scheduleId);
    const bookings = scheduleService.getBookingsByScheduleId(scheduleId);

    const modal = this.createModal(`预订列表 - ${schedule?.name || '未知日程'}`);
    const content = modal.querySelector('.modal-content') as HTMLElement;

    if (bookings.length === 0) {
      content.innerHTML += `
        <div class="empty-state">
          <p>暂无预订</p>
          <div style="margin-top: 1rem;">
            <button id="back-to-schedules" class="btn btn-secondary">返回日程列表</button>
          </div>
        </div>
      `;
    } else {
      content.innerHTML += `
        <div class="bookings-list">
          ${bookings.map(booking => `
            <div class="booking-card">
              <h4>${booking.guestName}</h4>
              <p><strong>邮箱：</strong>${booking.guestEmail}</p>
              <p><strong>日期：</strong>${booking.date}</p>
              <p><strong>时间：</strong>${booking.startTime} - ${booking.endTime}</p>
              ${booking.notes ? `<p><strong>备注：</strong>${booking.notes}</p>` : ''}
            </div>
          `).join('')}
          
          <div style="margin-top: 2rem;">
            <button id="back-to-schedules" class="btn btn-secondary">返回日程列表</button>
          </div>
        </div>
      `;
    }

    const backBtn = content.querySelector('#back-to-schedules') as HTMLButtonElement;
    backBtn.addEventListener('click', () => {
      this.closeModal(modal);
      this.showSchedulesListModal();
    });

    modal.classList.add('active');
  }

  private showIntegrationsModal(): void {
    const integrations = scheduleService.getIntegrations();
    const modal = this.createModal('应用集成');
    const content = modal.querySelector('.modal-content') as HTMLElement;

    content.innerHTML += `
      <div class="integrations-modal">
        <p class="modal-description">连接您喜爱的应用程序，进一步简化您的日程安排流程</p>
        
        <div class="integrations-list">
          ${integrations.map(integration => `
            <div class="integration-item ${integration.connected ? 'connected' : ''}" data-id="${integration.id}">
              <div style="flex: 1;">
                <h4>${integration.name}</h4>
                <p>类型: ${this.getIntegrationTypeLabel(integration.type)}</p>
                ${integration.connectedAt ? `<p style="font-size: 0.85rem; color: #10b981;">已连接</p>` : ''}
              </div>
              <button class="btn ${integration.connected ? 'btn-secondary' : 'btn-primary'} toggle-connection" data-id="${integration.id}">
                ${integration.connected ? '断开连接' : '连接'}
              </button>
            </div>
          `).join('')}
        </div>
        
        <div style="margin-top: 2rem;">
          <button id="close-integrations" class="btn btn-secondary">关闭</button>
        </div>
      </div>
    `;

    const toggleButtons = content.querySelectorAll('.toggle-connection');
    toggleButtons.forEach(btn => {
      btn.addEventListener('click', (e) => {
        const integrationId = (e.target as HTMLElement).getAttribute('data-id');
        if (integrationId) {
          const integration = integrations.find(i => i.id === integrationId);
          if (integration) {
            if (integration.connected) {
              scheduleService.disconnectIntegration(integrationId);
            } else {
              scheduleService.connectIntegration(integrationId);
            }
            this.closeModal(modal);
            this.showIntegrationsModal();
          }
        }
      });
    });

    const closeBtn = content.querySelector('#close-integrations') as HTMLButtonElement;
    closeBtn.addEventListener('click', () => {
      this.closeModal(modal);
    });

    modal.classList.add('active');
  }

  private getIntegrationTypeLabel(type: string): string {
    const labels: Record<string, string> = {
      'calendar': '日历',
      'video': '视频会议',
      'communication': '通讯',
      'other': '其他'
    };
    return labels[type] || type;
  }

  private createModal(title: string): HTMLElement {
    const modal = document.createElement('div');
    modal.className = 'modal';
    
    modal.innerHTML = `
      <div class="modal-content">
        <button class="modal-close">&times;</button>
        <h2 class="modal-header">${title}</h2>
      </div>
    `;

    document.body.appendChild(modal);

    const closeBtn = modal.querySelector('.modal-close');
    if (closeBtn) {
      closeBtn.addEventListener('click', () => this.closeModal(modal));
    }

    modal.addEventListener('click', (e) => {
      if (e.target === modal) {
        this.closeModal(modal);
      }
    });

    return modal;
  }

  private closeModal(modal: HTMLElement): void {
    modal.classList.remove('active');
    setTimeout(() => {
      modal.remove();
    }, 300);
  }

  private renderSchedulesList(): void {
    const schedules = scheduleService.getSchedules();
    const featuresSection = document.querySelector('.features');
    
    if (!featuresSection) return;

    let schedulesContainer = featuresSection.nextElementSibling as HTMLElement;
    if (schedulesContainer && schedulesContainer.id !== 'schedules-section') {
      const section = document.createElement('section');
      section.id = 'schedules-section';
      section.className = 'schedules-section';
      section.innerHTML = `
        <div class="container">
          <h2 class="section-title">我的日程</h2>
          <div class="schedules-grid" id="schedules-grid"></div>
          <div style="margin-top: 2rem; text-align: center;">
            <button id="manage-schedules" class="btn btn-primary">管理日程</button>
          </div>
        </div>
      `;
      featuresSection.after(section);

      const manageBtn = section.querySelector('#manage-schedules') as HTMLButtonElement;
      manageBtn.addEventListener('click', () => this.showSchedulesListModal());
    }

    const schedulesGrid = document.getElementById('schedules-grid');
    if (schedulesGrid) {
      if (schedules.length === 0) {
        schedulesGrid.innerHTML = `
          <div class="empty-state">
            <p>暂无日程安排</p>
          </div>
        `;
      } else {
        schedulesGrid.innerHTML = schedules.map(schedule => `
          <div class="schedule-card">
            <h3>${schedule.name}</h3>
            <p class="schedule-description">${schedule.description || '无描述'}</p>
            <p class="schedule-duration">时长: ${schedule.duration} 分钟</p>
          </div>
        `).join('');
      }
    }
  }

  private renderIntegrationsList(): void {
    const integrationsSection = document.getElementById('integrations');
    
    if (!integrationsSection) return;

    let manageBtn = integrationsSection.querySelector('#manage-integrations');
    if (!manageBtn) {
      const container = integrationsSection.querySelector('.container');
      if (container) {
        const btnContainer = document.createElement('div');
        btnContainer.style.cssText = 'margin-top: 2rem; text-align: center;';
        btnContainer.innerHTML = `
          <button id="manage-integrations" class="btn btn-primary">管理集成</button>
        `;
        container.appendChild(btnContainer);

        const btn = btnContainer.querySelector('#manage-integrations') as HTMLButtonElement;
        btn.addEventListener('click', () => this.showIntegrationsModal());
      }
    }
  }
}

document.addEventListener('DOMContentLoaded', () => {
  new App();
});
