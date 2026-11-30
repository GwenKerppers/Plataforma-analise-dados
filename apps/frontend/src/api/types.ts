import type { components } from "./schema";

type Schemas = components["schemas"];

export type LoginIn = Schemas["LoginIn"];
export type MessageOut = Schemas["MessageOut"];
export type PasswordResetConfirmIn = Schemas["PasswordResetConfirmIn"];
export type PasswordResetRequestIn = Schemas["PasswordResetRequestIn"];
export type RegisterIn = Schemas["RegisterIn"];
export type SessionOut = Schemas["SessionOut"];
export type TokenOut = Schemas["TokenOut"];
export type UserOut = Schemas["UserOut"];
