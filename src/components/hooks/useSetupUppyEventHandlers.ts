import {useUppyEvent} from "@uppy/react";
import Uppy from "@uppy/core";

export const useSetupUppyEventHandlers = (
  uppy: Uppy,
  props: {
    uploadId?: string;
    setProps?: (props: Record<string, any>) => void;
    autoClearOnComplete?: boolean;
  },
) => {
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
