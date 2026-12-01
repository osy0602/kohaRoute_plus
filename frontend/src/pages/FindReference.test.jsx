import { fireEvent, render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import '@testing-library/jest-dom/vitest';
import { apiRequest } from '../api/http';
import FindReference from './FindReference';

vi.mock('../api/http', () => ({ apiRequest: vi.fn() }));

function fillAndSubmit({ name = 'Aroha Smith', phone = '021 555 0101', date = '2026-12-03' } = {}) {
  fireEvent.change(screen.getByLabelText('Your name'), { target: { value: name } });
  fireEvent.change(screen.getByLabelText('Phone number'), { target: { value: phone } });
  fireEvent.change(screen.getByLabelText('Pickup date'), { target: { value: date } });
  fireEvent.click(screen.getByRole('button', { name: 'Find reference' }));
}

function renderPage() {
  return render(
    <MemoryRouter>
      <FindReference />
    </MemoryRouter>,
  );
}

describe('FindReference', () => {
  beforeEach(() => vi.clearAllMocks());

  it('sends the three details and shows the reference with a tracking link', async () => {
    apiRequest.mockResolvedValue({
      bookings: [{ reference: 'KR-FIND-ONE', pickup_date: '2026-12-03', status: 'pending' }],
    });
    renderPage();
    fillAndSubmit({ name: '  Aroha Smith ' });

    expect(await screen.findByText('KR-FIND-ONE')).toBeInTheDocument();
    expect(screen.getByText('Thursday, 3 December 2026 · Pending')).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Track this booking' })).toHaveAttribute(
      'href',
      '/track?reference=KR-FIND-ONE',
    );
    expect(apiRequest).toHaveBeenCalledWith('/api/bookings/find-reference', {
      method: 'POST',
      body: {
        donor_name: 'Aroha Smith',
        contact_number: '021 555 0101',
        pickup_date: '2026-12-03',
      },
    });
  });

  it('lists every booking when more than one matches', async () => {
    apiRequest.mockResolvedValue({
      bookings: [
        { reference: 'KR-A', pickup_date: '2026-12-03', status: 'pending' },
        { reference: 'KR-B', pickup_date: '2026-12-03', status: 'approved' },
      ],
    });
    renderPage();
    fillAndSubmit();
    expect(await screen.findByText('KR-A')).toBeInTheDocument();
    expect(screen.getByText('KR-B')).toBeInTheDocument();
    expect(screen.getByText('Your booking references')).toBeInTheDocument();
  });

  it('shows one generic message when nothing matches', async () => {
    apiRequest.mockRejectedValue({ status: 404, message: 'No booking matches those details.' });
    renderPage();
    fillAndSubmit();
    expect(await screen.findByText('No booking matches those details.')).toBeInTheDocument();
  });

  it('shows the wait message after too many attempts', async () => {
    apiRequest.mockRejectedValue({
      status: 429,
      message: 'Too many attempts. Please wait and try again.',
    });
    renderPage();
    fillAndSubmit();
    expect(
      await screen.findByText('Too many attempts. Please wait and try again.'),
    ).toBeInTheDocument();
  });

  it('asks for all three details before calling the server', () => {
    renderPage();
    fillAndSubmit({ phone: '' });
    expect(screen.getByText('Enter your name, phone number and pickup date.')).toBeInTheDocument();
    expect(apiRequest).not.toHaveBeenCalled();
  });
});
