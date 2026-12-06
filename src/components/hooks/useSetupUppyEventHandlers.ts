import {useEffect, useRef} from "react";
import {useUppyEvent} from "@uppy/react";
import Uppy, {UppyFile} from "@uppy/core";

interface RejectedFileEntry {
  name: string | null;
  size: number | null;
  type: string | null;
  error: string;
}

const resolveLastModifiedSeconds = (file: UppyFile<any, any>): number | null => {
  const fromMeta = file.meta?.lastModified;
  const fromData = !file.isRemote && file.data instanceof File ? file.data.lastModified : undefined;
  const rawMs = typeof fromMeta === "number" ? fromMeta : fromData;
  if (typeof rawMs !== "number" || !Number.isFinite(rawMs) || rawMs < 0) {
    return null;
  }
  return Math.trunc(rawMs) / 1000;
};

const resolveRelativePath = (file: UppyFile<any, any>): string | null => {
  const raw = file.meta?.relativePath;
  if (typeof raw !== "string") {
    return null;
  }
  const normalized = raw.replace(/\\/g, "/").replace(/^\/+/, "");
  return normalized.includes("/") ? normalized : null;
};

export const useSetupUppyEventHandlers = (
  uppy: Uppy,
  props: {
    uploadId?: string;
    setProps?: (props: Record<string, any>) => void;
    autoClearOnComplete?: boolean;
  },
) => {
  const mountedRef = useRef(true);
  const pendingRejectedRef = useRef<RejectedFileEntry[]>([]);
  const flushScheduledRef = useRef(false);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      pendingRejectedRef.current = [];
      flushScheduledRef.current = false;
    };
  }, []);

  useUppyEvent(uppy, "restriction-failed", (file, error) => {
    if (!props.setProps) return;

    pendingRejectedRef.current.push({
      name: file?.name ?? null,
      size: typeof file?.size === "number" ? file.size : null,
      type: file?.type || null,
      error: error?.message || "Restriction failed",
    });

    if (!flushScheduledRef.current) {
      flushScheduledRef.current = true;
      queueMicrotask(() => {
        flushScheduledRef.current = false;
        if (!mountedRef.current || !props.setProps) return;
        const rejectedFiles = pendingRejectedRef.current.splice(0);
        if (rejectedFiles.length > 0) {
          props.setProps({rejectedFiles});
        }
      });
    }
  });

  useUppyEvent(uppy, "upload", () => {
    if (!props.setProps) return;

    props.setProps({isUploading: true});
  });

  useUppyEvent(uppy, "complete", (result) => {
    if (!props.setProps) return;

    const uploadedFiles = result.successful?.map((f) => {
      const serverUploadId = f.response?.body?.upload_id;

      return {
        name: f.name,
        size: f.size,
        type: f.type,
        last_modified: resolveLastModifiedSeconds(f),
        relative_path: resolveRelativePath(f),
        upload_id: typeof serverUploadId === "string" ? serverUploadId : props.uploadId || "",
        response: {
          status: f.response?.status || 200,
          filename: f.response?.body?.filename || f.name,
        },
      };
    });

    const failedFiles = result.failed?.map((f) => ({
      name: f.name,
      error: f.error || "Unknown error",
    }));

    props.setProps({
      uploadedFiles,
      failedFiles,
      isUploading: false,
    });

    // Auto-clear when the upload batch completes (Uppy `complete` event).
    // uploadedFiles / failedFiles are set above before clearing.
    if (props.autoClearOnComplete) uppy.clear();
  });
};
