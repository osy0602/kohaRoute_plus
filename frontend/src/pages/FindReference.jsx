import { useState } from 'react';
import {
  Alert,
  Box,
  Button,
  Container,
  Link,
  List,
  ListItem,
  Paper,
  Stack,
  TextField,
  Typography,
} from '@mui/material';
import { Link as RouterLink } from 'react-router-dom';
import { apiRequest } from '../api/http';

const NO_MATCH = 'No booking matches those details.';

const STATUS_LABELS = {
  pending: 'Pending',
  approved: 'Approved',
  rejected: 'Rejected',
  scheduled: 'Scheduled',
  completed: 'Completed',
  missed: 'Missed',
};

function formatDate(value) {
  return new Intl.DateTimeFormat('en-NZ', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  }).format(new Date(`${value}T12:00:00`));
}

/** Donors who lost their reference enter name, phone and pickup date to get it back. */
export default function FindReference() {
  const [form, setForm] = useState({ donorName: '', contactNumber: '', pickupDate: '' });
  const [results, setResults] = useState(null);
  const [error, setError] = useState('');
  const [isLoading, setIsLoading] = useState(false);

  function update(field) {
    return (event) => setForm((current) => ({ ...current, [field]: event.target.value }));
  }

  async function handleSubmit(event) {
    event.preventDefault();
    const donorName = form.donorName.trim();
    const contactNumber = form.contactNumber.trim();
    if (!donorName || !contactNumber || !form.pickupDate) {
      setError('Enter your name, phone number and pickup date.');
      setResults(null);
      return;
    }

    setIsLoading(true);
    setError('');
    setResults(null);
    try {
      const response = await apiRequest('/api/bookings/find-reference', {
        method: 'POST',
        body: {
          donor_name: donorName,
          contact_number: contactNumber,
          pickup_date: form.pickupDate,
        },
      });
      setResults(response.bookings);
    } catch (requestError) {
      setError(requestError.status === 404 ? NO_MATCH : requestError.message);
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <Container maxWidth="sm" sx={{ py: { xs: 3, sm: 6 } }}>
      <Stack direction="row" justifyContent="space-between" alignItems="center" sx={{ mb: 4 }}>
        <Typography variant="overline" color="primary.main">
          Te Manawa Community Centre
        </Typography>
        <Link component={RouterLink} to="/track" underline="hover">
          Track a booking
        </Link>
      </Stack>
      <Typography component="h1" variant="h3" sx={{ mb: 1 }}>
        Find my reference
      </Typography>
      <Typography color="text.secondary" sx={{ mb: 3 }}>
        Enter the same name and phone number you used when booking, and the pickup date you chose.
      </Typography>

      <Box component="form" onSubmit={handleSubmit} noValidate sx={{ display: 'grid', gap: 2 }}>
        <TextField
          label="Your name"
          value={form.donorName}
          onChange={update('donorName')}
          inputProps={{ maxLength: 120 }}
          autoComplete="name"
          fullWidth
        />
        <TextField
          label="Phone number"
          value={form.contactNumber}
          onChange={update('contactNumber')}
          inputProps={{ maxLength: 32 }}
          type="tel"
          autoComplete="tel"
          fullWidth
        />
        <TextField
          label="Pickup date"
          type="date"
          value={form.pickupDate}
          onChange={update('pickupDate')}
          InputLabelProps={{ shrink: true }}
          fullWidth
        />
        <Button type="submit" variant="contained" size="large" disabled={isLoading}>
          {isLoading ? 'Searching…' : 'Find reference'}
        </Button>
      </Box>

      {error && (
        <Alert severity={error === NO_MATCH ? 'info' : 'error'} sx={{ mt: 3 }}>
          {error}
        </Alert>
      )}

      {results && (
        <Paper variant="outlined" sx={{ mt: 3, p: 2.5, borderRadius: 1 }}>
          <Typography variant="overline" color="text.secondary">
            {results.length === 1 ? 'Your booking reference' : 'Your booking references'}
          </Typography>
          <List disablePadding>
            {results.map((item) => (
              <ListItem key={item.reference} disableGutters sx={{ display: 'block', py: 1 }}>
                <Typography component="p" variant="h5" sx={{ wordBreak: 'break-all' }}>
                  {item.reference}
                </Typography>
                <Typography color="text.secondary">
                  {formatDate(item.pickup_date)} · {STATUS_LABELS[item.status] ?? item.status}
                </Typography>
                <Link
                  component={RouterLink}
                  to={`/track?reference=${encodeURIComponent(item.reference)}`}
                  underline="hover"
                >
                  Track this booking
                </Link>
              </ListItem>
            ))}
          </List>
        </Paper>
      )}
    </Container>
  );
}
