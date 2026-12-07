import Uppy from "@uppy/core";
import XHRUpload from "@uppy/xhr-upload";
import {UppyCore} from "../types/Uploader";

export const buildUppyCoreOptions = (props: Omit<UppyCore, "uploadUrl" | "uploadId">) => ({
  autoProceed: props.autoProceed ?? false,
  allowMultipleUploadBatches: props.allowMultipleUploadBatches ?? true,
  restrictions: {
    maxFileSize: props.maxFileSize ?? null,
    minFileSize: props.minFileSize ?? null,
    maxTotalFileSize: props.maxTotalFileSize ?? null,
    maxNumberOfFiles: props.maxNumberOfFiles ?? null,
    minNumberOfFiles: props.minNumberOfFiles ?? null,
    allowedFileTypes: props.allowedFileTypes ?? null,
  },
});

const createUppy = (props: UppyCore) => {
  const {uploadUrl: endpoint, uploadId, ...coreOptions} = props;

  const uppy = new Uppy({
    ...buildUppyCoreOptions(coreOptions),

    /**
     * Whether to send debugging and warning logs
     * [WARNING: Remember that for development only!!!]
     */
    debug: false,
  });

  uppy.setMeta({uploadId});

  uppy.on("file-added", (file) => {
    if (
      !file.isRemote &&
      file.data instanceof File &&
      Number.isFinite(file.data.lastModified) &&
      file.data.lastModified >= 0
    ) {
      uppy.setFileMeta(file.id, {lastModified: Math.trunc(file.data.lastModified)});
    }
  });

  uppy.use(XHRUpload, {
    endpoint,
    fieldName: "file",
  });

  return uppy;
};

export default createUppy;
