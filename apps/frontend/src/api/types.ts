import type { components } from "./schema";

type Schemas = components["schemas"];

export type LoginIn = Schemas["LoginIn"];
export type RegisterIn = Schemas["RegisterIn"];
export type SessionOut = Schemas["SessionOut"];
export type TokenOut = Schemas["TokenOut"];
export type UserOut = Schemas["UserOut"];
