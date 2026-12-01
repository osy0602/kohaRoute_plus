import { fireEvent, render, screen, waitFor, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import '@testing-library/jest-dom/vitest';
import AdminDriversPage from './AdminDriversPage';
import {
  createAdminDriver,
  deactivateAdminDriver,
  getAdminDrivers,
  reactivateAdminDriver,
  resetAdminDriverPassword,
} from '../api/adminDrivers';

vi.mock('../auth/AuthContext', () => ({
  useAuth: () => ({ user: { full_name: 'Review Admin' }, logout: vi.fn() }),
}));
vi.mock('../api/adminDrivers', () => ({
  createAdminDriver: vi.fn(),
  deactivateAdminDriver: vi.fn(),
  getAdminDrivers: vi.fn(),
  reactivateAdminDriver: vi.fn(),
  resetAdminDriverPassword: vi.fn(),
}));

const activeDriver = {
  id: 2,
  full_name: 'Demo Driver 1',
  email: 'driver1@koharoute.test',
  is_active: true,
  created_at: '2026-12-01T00:00:00',
};
const inactiveDriver = {
  id: 3,
  full_name: 'Old Driver',
  email: 'old@koharoute.test',
  is_active: false,
  created_at: '2026-12-01T00:00:00',
};

function renderDrivers() {
  return render(
    <MemoryRouter>
      <AdminDriversPage />
    </MemoryRouter>,
  );
}

describe('AdminDriversPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    getAdminDrivers.mockResolvedValue([activeDriver, inactiveDriver]);
    createAdminDriver.mockResolvedValue({
      ...activeDriver,
      id: 9,
      full_name: 'Aroha Smith',
      email: 'aroha@koha.nz',
    });
    deactivateAdminDriver.mockResolvedValue({ ...activeDriver, is_active: false });
    reactivateAdminDriver.mockResolvedValue({ ...inactiveDriver, is_active: true });
    resetAdminDriverPassword.mockResolvedValue(activeDriver);
  });

  it('lists drivers with email and status, and explains the 3-route limit', async () => {
    renderDrivers();
    expect(await screen.findByText('Demo Driver 1')).toBeInTheDocument();
    expect(screen.getByText('driver1@koharoute.test')).toBeInTheDocument();
    expect(screen.getByText('Active')).toBeInTheDocument();
    expect(screen.getByText('Inactive')).toBeInTheDocument();
    expect(screen.getByText('1 active of 2 drivers')).toBeInTheDocument();
    expect(screen.getByText(/at most 3 driver and vehicle pairs/)).toBeInTheDocument();
  });

  it('blocks invalid values and then creates a driver', async () => {
    renderDrivers();
    fireEvent.click(await screen.findByRole('button', { name: 'Add driver' }));
    const dialog = screen.getByRole('dialog', { name: 'Add driver' });

    fireEvent.click(within(dialog).getByRole('button', { name: 'Add driver' }));
    expect(within(dialog).getByText('Enter the driver’s name.')).toBeInTheDocument();
    expect(within(dialog).getByText('Enter a valid email address.')).toBeInTheDocument();
    expect(within(dialog).getByText('Use at least 10 characters.')).toBeInTheDocument();
    expect(createAdminDriver).not.toHaveBeenCalled();

    fireEvent.change(within(dialog).getByLabelText(/Full name/), {
      target: { value: '  Aroha Smith ' },
    });
    fireEvent.change(within(dialog).getByLabelText(/Email/), {
      target: { value: ' Aroha@Koha.NZ ' },
    });
    fireEvent.change(within(dialog).getByLabelText(/Temporary password/), {
      target: { value: 'Driver-Pass-2026' },
    });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Add driver' }));

    await waitFor(() =>
      expect(createAdminDriver).toHaveBeenCalledWith({
        full_name: 'Aroha Smith',
        email: 'aroha@koha.nz',
        password: 'Driver-Pass-2026',
      }),
    );
    expect(
      await screen.findByText('Aroha Smith can now log in as aroha@koha.nz.'),
    ).toBeInTheDocument();
    expect(getAdminDrivers).toHaveBeenCalledTimes(2);
  });

  it('shows a duplicate email error from the server', async () => {
    createAdminDriver.mockRejectedValue(
      new Error('That email is already used by another staff account.'),
    );
    renderDrivers();
    fireEvent.click(await screen.findByRole('button', { name: 'Add driver' }));
    const dialog = screen.getByRole('dialog', { name: 'Add driver' });
    fireEvent.change(within(dialog).getByLabelText(/Full name/), { target: { value: 'Copy' } });
    fireEvent.change(within(dialog).getByLabelText(/Email/), {
      target: { value: 'driver1@koharoute.test' },
    });
    fireEvent.change(within(dialog).getByLabelText(/Temporary password/), {
      target: { value: 'Driver-Pass-2026' },
    });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Add driver' }));
    expect(
      await screen.findByText('That email is already used by another staff account.'),
    ).toBeInTheDocument();
  });

  it('resets a driver password', async () => {
    renderDrivers();
    await screen.findByText('Demo Driver 1');
    fireEvent.click(screen.getAllByRole('button', { name: 'Reset password' })[0]);
    const dialog = screen.getByRole('dialog', { name: 'Reset password' });
    fireEvent.change(within(dialog).getByLabelText(/New password/), {
      target: { value: 'short' },
    });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Save password' }));
    expect(within(dialog).getByText('Use at least 10 characters.')).toBeInTheDocument();
    expect(resetAdminDriverPassword).not.toHaveBeenCalled();

    fireEvent.change(within(dialog).getByLabelText(/New password/), {
      target: { value: 'Brand-New-Pass-1' },
    });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Save password' }));
    await waitFor(() =>
      expect(resetAdminDriverPassword).toHaveBeenCalledWith(2, 'Brand-New-Pass-1'),
    );
    expect(await screen.findByText('Password changed for Demo Driver 1.')).toBeInTheDocument();
  });

  it('deactivates after confirmation and reactivates an inactive driver', async () => {
    renderDrivers();
    await screen.findByText('Demo Driver 1');
    fireEvent.click(screen.getByRole('button', { name: 'Deactivate' }));
    const dialog = screen.getByRole('dialog', { name: 'Deactivate driver?' });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Deactivate' }));
    await waitFor(() => expect(deactivateAdminDriver).toHaveBeenCalledWith(2));
    expect(await screen.findByText('Demo Driver 1 can no longer log in.')).toBeInTheDocument();

    fireEvent.click(await screen.findByRole('button', { name: 'Reactivate' }));
    await waitFor(() => expect(reactivateAdminDriver).toHaveBeenCalledWith(3));
  });

  it('shows the server message when a driver is still on a route', async () => {
    deactivateAdminDriver.mockRejectedValue(
      new Error('This driver is on a Planned or In progress route.'),
    );
    renderDrivers();
    await screen.findByText('Demo Driver 1');
    fireEvent.click(screen.getByRole('button', { name: 'Deactivate' }));
    const dialog = screen.getByRole('dialog', { name: 'Deactivate driver?' });
    fireEvent.click(within(dialog).getByRole('button', { name: 'Deactivate' }));
    expect(
      await screen.findByText('This driver is on a Planned or In progress route.'),
    ).toBeInTheDocument();
  });
});
