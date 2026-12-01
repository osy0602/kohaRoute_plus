import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { CssBaseline, ThemeProvider } from "@mui/material";
import theme from "./theme";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider } from "./auth/AuthContext";
import BookPickup from "./pages/BookPickup";
import TrackBooking from "./pages/TrackBooking";
import { staffRoutes } from "./routes/staffRoutes";
import FindReference from "./pages/FindReference";
function App() {
    return (
        <AuthProvider>
            <Routes>
                <Route path="/" element={<Navigate to="/book" replace />} />
                <Route path="/book" element={<BookPickup />} />
                <Route path="/track" element={<TrackBooking />} />
                <Route path="/track/find-reference" element={<FindReference />} />
                {staffRoutes}
                <Route path="*" element={<Navigate to="/book" replace />} />
            </Routes>
        </AuthProvider>
    );
}

createRoot(document.getElementById("root")).render(
    <StrictMode>
        <ThemeProvider theme={theme}>
            <CssBaseline />
            <BrowserRouter>
                <App />
            </BrowserRouter>
        </ThemeProvider>
    </StrictMode>,
);