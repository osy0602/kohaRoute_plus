import { useEffect, useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Container,
  Dialog,
  DialogActions,
  DialogContent,
  DialogTitle,
  Link,
  Stack,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  TextField,
  Typography,
} from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import { useAuth } from '../auth/AuthContext';
import {
  createAdminDriver,
  deactivateAdminDriver,
  getAdminDrivers,
  reactivateAdminDriver,
  resetAdminDriverPassword,
} from '../api/adminDrivers';

// Must match MIN_DRIVER_PASSWORD_LENGTH in backend/app/services/driver_account_service.py.
export const MIN_PASSWORD_LENGTH = 10;
const PASSWORD_HINT = `At least ${MIN_PASSWORD_LENGTH} characters. Give it to the driver in person.`;

const EMPTY_DRIVER = { full_name: '', email: '', password: '' };

function passwordError(password) {
  return password.length < MIN_PASSWORD_LENGTH
    ? `Use at least ${MIN_PASSWORD_LENGTH} characters.`
    : undefined;
}

function validateDriver(form) {
  const errors = {};
  if (!form.full_name.trim()) errors.full_name = 'Enter the driver’s name.';
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(form.email.trim())) {
    errors.email = 'Enter a valid email address.';
  }
  const passwordProblem = passwordError(form.password);
  if (passwordProblem) errors.password = passwordProblem;
  return errors;
}

export default function AdminDriversPage() {
  const { user, logout } = useAuth();
  const [drivers, setDrivers] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');
  const [notice, setNotice] = useState('');
  const [addOpen, setAddOpen] = useState(false);
  const [form, setForm] = useState(EMPTY_DRIVER);
  const [fieldErrors, setFieldErrors] = useState({});
  const [passwordDriver, setPasswordDriver] = useState(null);
  const [newPassword, setNewPassword] = useState('');
  const [newPasswordError, setNewPasswordError] = useState('');
  const [deactivatingDriver, setDeactivatingDriver] = useState(null);
  const [isSaving, setIsSaving] = useState(false);

  async function loadDrivers() {
    setIsLoading(true);
    setError('');
    try {
      setDrivers(await getAdminDrivers());
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    loadDrivers();
  }, []);

  function openAddDialog() {
    setForm(EMPTY_DRIVER);
    setFieldErrors({});
    setError('');
    setAddOpen(true);
  }

  function updateField(name) {
    return (event) => setForm((current) => ({ ...current, [name]: event.target.value }));
  }

  async function submitDriver(event) {
    event.preventDefault();
    const errors = validateDriver(form);
    setFieldErrors(errors);
    setError('');
    if (Object.keys(errors).length) return;

    setIsSaving(true);
    try {
      const created = await createAdminDriver({
        full_name: form.full_name.trim(),
        email: form.email.trim().toLowerCase(),
        password: form.password,
      });
      setAddOpen(false);
      setForm(EMPTY_DRIVER);
      setNotice(`${created.full_name} can now log in as ${created.email}.`);
      await loadDrivers();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSaving(false);
    }
  }

  function openPasswordDialog(driver) {
    setPasswordDriver(driver);
    setNewPassword('');
    setNewPasswordError('');
    setError('');
  }

  async function submitPassword(event) {
    event.preventDefault();
    const problem = passwordError(newPassword);
    setNewPasswordError(problem ?? '');
    if (problem || !passwordDriver) return;

    setIsSaving(true);
    try {
      await resetAdminDriverPassword(passwordDriver.id, newPassword);
      setNotice(`Password changed for ${passwordDriver.full_name}.`);
      setPasswordDriver(null);
      setNewPassword('');
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSaving(false);
    }
  }

  async function confirmDeactivation() {
    if (!deactivatingDriver) return;
    setIsSaving(true);
    setError('');
    try {
      await deactivateAdminDriver(deactivatingDriver.id);
      setNotice(`${deactivatingDriver.full_name} can no longer log in.`);
      setDeactivatingDriver(null);
      await loadDrivers();
    } catch (requestError) {
      setDeactivatingDriver(null);
      setError(requestError.message);
    } finally {
      setIsSaving(false);
    }
  }

  async function reactivateDriver(driver) {
    setIsSaving(true);
    setError('');
    try {
      await reactivateAdminDriver(driver.id);
      setNotice(`${driver.full_name} is active again and can be chosen for routes.`);
      await loadDrivers();
    } catch (requestError) {
      setError(requestError.message);
    } finally {
      setIsSaving(false);
    }
  }

  const activeCount = drivers.filter((driver) => driver.is_active).length;

  return (
    <Container maxWidth="lg" sx={{ py: { xs: 2, sm: 4 } }}>
      <Stack
        direction={{ xs: 'column', sm: 'row' }}
        spacing={1.5}
        justifyContent="space-between"
        alignItems={{ xs: 'stretch', sm: 'center' }}
        sx={{ mb: 3 }}
      >
        <Box>
          <Typography variant="overline" color="primary.main">
            KohaRoute · Admin
          </Typography>
          <Typography component="h1" variant="h4">
            Drivers
          </Typography>
        </Box>
        <Stack direction="row" spacing={2} alignItems="center">
          <Typography color="text.secondary">{user?.full_name}</Typography>
          <Button variant="outlined" onClick={logout}>
            Log out
          </Button>
        </Stack>
      </Stack>

      <Stack direction="row" spacing={2} alignItems="center" flexWrap="wrap" sx={{ mb: 2 }}>
        <Link component={RouterLink} to="/admin" underline="hover">
          Booking review
        </Link>
        <Link component={RouterLink} to="/admin/vehicles" underline="hover">
          Vehicles
        </Link>
        <Link component={RouterLink} to="/admin/routes" underline="hover">
          Route planning
        </Link>
        <Button variant="contained" onClick={openAddDialog}>
          Add driver
        </Button>
      </Stack>

      <Typography variant="body2" color="text.secondary" sx={{ mb: 2 }}>
        Route generation can use at most 3 driver and vehicle pairs per day (an OpenRouteService
        limit), so extra drivers are spares, not extra routes.
      </Typography>

      {notice && (
        <Alert severity="success" onClose={() => setNotice('')} sx={{ mb: 2 }}>
          {notice}
        </Alert>
      )}
      {error && (
        <Alert severity="error" onClose={() => setError('')} sx={{ mb: 2 }}>
          {error}
        </Alert>
      )}

      <TableContainer sx={{ overflowX: 'auto' }}>
        <Table size="small" aria-label="Driver accounts">
          <TableHead>
            <TableRow>
              <TableCell>Name</TableCell>
              <TableCell>Email (login)</TableCell>
              <TableCell>Status</TableCell>
              <TableCell align="right">Actions</TableCell>
            </TableRow>
          </TableHead>
          <TableBody>
            {isLoading && (
              <TableRow>
                <TableCell colSpan={4}>Loading drivers…</TableCell>
              </TableRow>
            )}
            {!isLoading && drivers.length === 0 && (
              <TableRow>
                <TableCell colSpan={4}>No drivers have been added.</TableCell>
              </TableRow>
            )}
            {!isLoading &&
              drivers.map((driver) => (
                <TableRow key={driver.id} hover>
                  <TableCell>{driver.full_name}</TableCell>
                  <TableCell>{driver.email}</TableCell>
                  <TableCell>{driver.is_active ? 'Active' : 'Inactive'}</TableCell>
                  <TableCell align="right">
                    <Stack direction="row" spacing={1} justifyContent="flex-end">
                      <Button size="small" onClick={() => openPasswordDialog(driver)}>
                        Reset password
                      </Button>
                      {driver.is_active ? (
                        <Button
                          size="small"
                          color="error"
                          onClick={() => setDeactivatingDriver(driver)}
                        >
                          Deactivate
                        </Button>
                      ) : (
                        <Button
                          size="small"
                          disabled={isSaving}
                          onClick={() => reactivateDriver(driver)}
                        >
                          Reactivate
                        </Button>
                      )}
                    </Stack>
                  </TableCell>
                </TableRow>
              ))}
          </TableBody>
        </Table>
      </TableContainer>
      {!isLoading && drivers.length > 0 && (
        <Typography variant="caption" color="text.secondary" sx={{ display: 'block', mt: 1 }}>
          {activeCount} active of {drivers.length} drivers
        </Typography>
      )}

      <Dialog open={addOpen} onClose={() => !isSaving && setAddOpen(false)} fullWidth maxWidth="xs">
        <DialogTitle>Add driver</DialogTitle>
        <DialogContent>
          <Box
            component="form"
            id="driver-form"
            noValidate
            onSubmit={submitDriver}
            sx={{ display: 'grid', gap: 2, pt: 1 }}
          >
            <TextField
              label="Full name"
              value={form.full_name}
              onChange={updateField('full_name')}
              error={Boolean(fieldErrors.full_name)}
              helperText={fieldErrors.full_name}
              inputProps={{ maxLength: 120 }}
              required
              fullWidth
            />
            <TextField
              label="Email"
              type="email"
              value={form.email}
              onChange={updateField('email')}
              error={Boolean(fieldErrors.email)}
              helperText={fieldErrors.email || 'The driver logs in with this email.'}
              autoComplete="off"
              required
              fullWidth
            />
            <TextField
              label="Temporary password"
              type="password"
              value={form.password}
              onChange={updateField('password')}
              error={Boolean(fieldErrors.password)}
              helperText={fieldErrors.password || PASSWORD_HINT}
              autoComplete="new-password"
              required
              fullWidth
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setAddOpen(false)} disabled={isSaving}>
            Cancel
          </Button>
          <Button type="submit" form="driver-form" variant="contained" disabled={isSaving}>
            Add driver
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={Boolean(passwordDriver)}
        onClose={() => !isSaving && setPasswordDriver(null)}
        fullWidth
        maxWidth="xs"
      >
        <DialogTitle>Reset password</DialogTitle>
        <DialogContent>
          <Box
            component="form"
            id="password-form"
            noValidate
            onSubmit={submitPassword}
            sx={{ display: 'grid', gap: 2, pt: 1 }}
          >
            <Typography>
              Set a new password for {passwordDriver?.full_name} ({passwordDriver?.email}).
            </Typography>
            <TextField
              label="New password"
              type="password"
              value={newPassword}
              onChange={(event) => setNewPassword(event.target.value)}
              error={Boolean(newPasswordError)}
              helperText={newPasswordError || PASSWORD_HINT}
              autoComplete="new-password"
              required
              fullWidth
            />
          </Box>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setPasswordDriver(null)} disabled={isSaving}>
            Cancel
          </Button>
          <Button type="submit" form="password-form" variant="contained" disabled={isSaving}>
            Save password
          </Button>
        </DialogActions>
      </Dialog>

      <Dialog
        open={Boolean(deactivatingDriver)}
        onClose={() => !isSaving && setDeactivatingDriver(null)}
        fullWidth
        maxWidth="xs"
      >
        <DialogTitle>Deactivate driver?</DialogTitle>
        <DialogContent>
          <Typography>
            {deactivatingDriver?.full_name} will not be able to log in and will not be offered for
            new routes. Their past routes are kept. You can reactivate them later.
          </Typography>
        </DialogContent>
        <DialogActions>
          <Button onClick={() => setDeactivatingDriver(null)} disabled={isSaving}>
            Cancel
          </Button>
          <Button color="error" onClick={confirmDeactivation} disabled={isSaving}>
            Deactivate
          </Button>
        </DialogActions>
      </Dialog>
    </Container>
  );
}
