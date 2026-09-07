import { api } from "./client";
import type { TokenResponse, User } from "../types/auth";

export interface RegisterPayload {
  email: string;
  password: string;
  full_name: string;
}

export interface LoginPayload {
  email: string;
  password: string;
}

export async function registerStudent(payload: RegisterPayload): Promise<User> {
  const { data } = await api.post<User>("/auth/register", { ...payload, role: "STUDENT" });
  return data;
}

export async function login(payload: LoginPayload): Promise<TokenResponse> {
  const { data } = await api.post<TokenResponse>("/auth/login", payload);
  return data;
}

export async function fetchCurrentUser(): Promise<User> {
  const { data } = await api.get<User>("/auth/me");
  return data;
}
