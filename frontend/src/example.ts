import type {Order} from './api'

// Synthetic input from docs/api_log.md, request 2. No prediction is stored here.
export const example: Order = {
  order_id: 'ORD000266', customer_id: 'C0861', order_date: '2026-05-08',
  order_hour: 22, city: 'Bengaluru', city_tier: 'Metro', cuisine_category: 'North Indian',
  membership_level: 'Gold', payment_mode: 'UPI', weather: 'Clear', items_count: 2,
  order_value_inr: 406, delivery_distance_km: 2.5, promised_eta_min: 30,
  actual_delivery_min: 134, restaurant_rating: 3.7, customer_age: 35,
  customer_tenure_days: 899, orders_last_90d: 15, avg_order_value_inr: 338, is_high_value_order: 0,
}
