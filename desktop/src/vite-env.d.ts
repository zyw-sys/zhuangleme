/// <reference types="vite/client" />

export type Platform = "windows" | "macos" | "linux";

export type Software = {
  id: number;
  name: string;
  slug: string;
  display_name: string;
  category: string;
  source_type: string;
  official_url: string;
  is_official_download: boolean;
  description: string;
  is_preset: boolean;
  select_count: number;
};

export type Version = {
  version: string;
  platform: string;
  is_stable: boolean;
  is_latest: boolean;
  source: string;
};

export type Plan = {
  id: number;
  software_id: number;
  software_name: string;
  display_name: string;
  version: string;
  platform: string;
  markdown: string;
  script_type: string;
  script_content: string;
  official_link: string;
  valid_count: number;
  invalid_count: number;
  select_count: number;
};

declare global {
  interface Window {
    zhuangleme?: {
      getPlatform: () => Promise<Platform>;
      openExternal: (url: string) => Promise<boolean>;
      runInstall: (payload: {
        script: string;
        scriptType: string;
        elevate?: boolean;
      }) => Promise<{ ok: boolean; code?: number; error?: string }>;
      cancelInstall: () => Promise<{ ok: boolean }>;
      onInstallLog: (cb: (data: { type: string; text: string; code?: number }) => void) => () => void;
    };
  }
}

export {};
