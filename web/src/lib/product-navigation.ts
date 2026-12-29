export type ProductArea =
  | 'timetable'
  | 'ai'
  | 'tasks'
  | 'plans'
  | 'reviews'
  | 'me'
  | 'learning'

export const primaryNavigation = [
  {
    key: 'learning',
    to: '/learning',
    label: '个性化学习推荐',
    symbol: 'school',
  },
  {
    key: 'timetable',
    to: '/calendar',
    label: '日历',
    symbol: 'calendar_month',
  },
  {
    key: 'tasks',
    to: '/tasks',
    label: '任务',
    symbol: 'checklist',
  },
  {
    key: 'ai',
    to: '/ai',
    label: 'AI',
    symbol: 'smart_toy',
  },
] as const
