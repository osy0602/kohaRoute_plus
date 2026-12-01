import { apiRequest } from './http';

/** Load active and inactive driver accounts for the Admin. */
export function getAdminDrivers() {
  return apiRequest('/api/admin/drivers');
}

/** Create a driver login: { full_name, email, password }. */
export function createAdminDriver(driver) {
  return apiRequest('/api/admin/drivers', { method: 'POST', body: driver });
}

/** Set a new password for a driver who forgot theirs. */
export function resetAdminDriverPassword(driverId, password) {
  return apiRequest(`/api/admin/drivers/${driverId}/password`, {
    method: 'PUT',
    body: { password },
  });
}

/** Stop a driver logging in, without deleting the account. */
export function deactivateAdminDriver(driverId) {
  return apiRequest(`/api/admin/drivers/${driverId}/deactivate`, { method: 'PATCH' });
}

/** Let an inactive driver log in and be chosen for routes again. */
export function reactivateAdminDriver(driverId) {
  return apiRequest(`/api/admin/drivers/${driverId}/reactivate`, { method: 'PATCH' });
}
