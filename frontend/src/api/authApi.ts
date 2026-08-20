import { apiClient } from "./client";

export type OtpPurpose = "EMAIL_VERIFICATION" | "LOGIN_2FA" | "PASSWORD_RESET";

export interface TokenPair {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

export interface LoginResult {
  otp_required: boolean;
  message: string;
  email?: string;
  access_token?: string;
  refresh_token?: string;
  token_type?: string;
  totp_required?: boolean;
}

export interface TOTPSetupResult {
  secret: string;
  otpauth_url: string;
}

export const authApi = {
  register: (full_name: string, email: string, password: string, confirm_password: string) =>
    apiClient.post("/auth/register", { full_name, email, password, confirm_password }),

  verifyEmail: (email: string, otp: string) => apiClient.post("/auth/verify-email", { email, otp }),

  resendOtp: (email: string, purpose: OtpPurpose = "EMAIL_VERIFICATION") =>
    apiClient.post("/auth/resend-otp", { email, purpose }),

  login: (email: string, password: string) =>
    apiClient.post<LoginResult>("/auth/login", { email, password }),

  verifyLoginOtp: (email: string, otp: string) =>
    apiClient.post<LoginResult>("/auth/verify-login-otp", { email, otp }),

  // Completes a login that returned totp_required=true, using a code from
  // the user's authenticator app instead of an emailed OTP.
  verifyLoginTotp: (email: string, code: string) =>
    apiClient.post<LoginResult>("/auth/verify-login-totp", { email, code }),

  // Sends the ID token from Google's sign-in flow to the backend, which
  // verifies it and either logs the user in or silently creates their
  // account (Google already verified their email, so no OTP step needed).
  google: (idToken: string) => apiClient.post<LoginResult>("/auth/google", { id_token: idToken }),

  refresh: (refresh_token: string) => apiClient.post<TokenPair>("/auth/refresh", { refresh_token }),

  logout: (refresh_token: string) => apiClient.post("/auth/logout", { refresh_token }),

  forgotPassword: (email: string) => apiClient.post("/auth/forgot-password", { email }),

  verifyResetOtp: (email: string, otp: string) =>
    apiClient.post<{ reset_token: string; message: string }>("/auth/verify-reset-otp", { email, otp }),

  resetPassword: (reset_token: string, new_password: string, confirm_password: string) =>
    apiClient.post("/auth/reset-password", { reset_token, new_password, confirm_password }),

  me: () => apiClient.get("/users/me"),

  // Authenticator-app 2FA management (current authenticated user only).
  totpSetup: () => apiClient.post<TOTPSetupResult>("/auth/2fa/totp/setup"),

  totpEnable: (code: string) => apiClient.post("/auth/2fa/totp/enable", { code }),

  totpDisable: (code: string) => apiClient.post("/auth/2fa/totp/disable", { code }),
};
