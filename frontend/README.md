# Student Portal — Frontend (Expo)

One codebase for iPhone, Android, and web, built with Expo + Expo Router + TypeScript,
wired up to the local FastAPI auth backend (no Firebase/Auth0/Supabase).

## Screens
Login · Register · Verify OTP (email verification / login 2FA / password reset, same screen) ·
Forgot Password · Reset Password · Dashboard (protected)

## 1. Install dependencies
```bash
npm install
```

## 2. Point it at your backend
```bash
cp .env.example .env
```
Edit `.env`:
```
EXPO_PUBLIC_API_URL=http://localhost:8000/api/v1
```
- **Web / iOS simulator**: `localhost` works.
- **Physical device or Android emulator**: replace `localhost` with your computer's LAN IP
  (e.g. `http://192.168.1.20:8000/api/v1`), and make sure that origin is in the backend's `CORS_ORIGINS`.

## 3. Run it
```bash
npm run web       # web browser
npm run ios       # iOS simulator (macOS only)
npm run android   # Android emulator
# or just:
npm start          # opens Expo Dev Tools, scan the QR code with Expo Go
```

## Google Sign-In setup
The "Continue with Google" button on Login/Register is hidden until it's configured, so
the app works fine without it -- do this whenever you're ready to enable it.

1. **Google Cloud Console** → create/select a project → **APIs & Services → Credentials**
   → **Create Credentials → OAuth client ID**. You need one client ID per platform you support:
   - **Web application** — for `npm run web`. Add these to *Authorized redirect URIs*:
     `https://auth.expo.io/@your-expo-username/student-portal` (Expo Go / dev) and
     `http://localhost:8081` (or whatever port `expo start --web` uses) for local web testing.
   - **iOS** — Bundle ID must match `app.json`'s `expo.ios.bundleIdentifier` (add one if you don't have it yet).
   - **Android** — Package name must match `expo.android.package`, plus your SHA-1 signing
     certificate fingerprint (`expo credentials:manager` or `eas credentials` can print it).
2. Copy the client ID(s) into **both**:
   - `frontend/.env` → `EXPO_PUBLIC_GOOGLE_WEB_CLIENT_ID` / `_IOS_CLIENT_ID` / `_ANDROID_CLIENT_ID`
   - `backend/.env` → `GOOGLE_CLIENT_ID_WEB` / `GOOGLE_CLIENT_ID_IOS` / `GOOGLE_CLIENT_ID_ANDROID`
     (the backend verifies the token's `aud` claim against these, so they must match exactly).
3. `npm install` to pull in `expo-auth-session`, `expo-crypto`, `expo-web-browser`.
4. Restart `expo start` (env vars are baked in at bundle time).

You only need to fill in the client ID(s) for the platform(s) you actually run — leave the
rest blank.

## How auth works here
- **Token storage**: access + refresh tokens are stored via `expo-secure-store` (OS keychain) on
  iOS/Android, and `localStorage` on web. Passwords are never stored on the device.
- **Attaching tokens**: `src/api/client.ts` adds `Authorization: Bearer <access_token>` to every request.
- **Auto-refresh**: on a `401`, the client silently calls `/auth/refresh` once, retries the original
  request, and logs the user out only if the refresh itself fails.
- **Route protection**: `app/(app)/_layout.tsx` redirects to `/login` if there's no authenticated user;
  `app/(auth)` holds the public auth screens. `app/index.tsx` picks the right starting screen.
- **Single login for everyone**: there's no separate student/provider/admin login — one account, one
  login screen, matching the backend's unified `users` table.

## Project structure
```
app/
  _layout.tsx            root providers + stack
  index.tsx               redirect based on auth state
  (auth)/
    login.tsx
    register.tsx
    verify-otp.tsx         handles EMAIL_VERIFICATION / LOGIN_2FA / PASSWORD_RESET
    forgot-password.tsx
    reset-password.tsx
  (app)/
    _layout.tsx             route guard
    dashboard.tsx
src/
  api/        axios client + typed auth API calls
  context/    AuthContext (tokens, current user, login/logout)
  components/ shared Button, Input, ScreenContainer
  theme/      color tokens
  utils/      storage abstraction, client-side validators
```
