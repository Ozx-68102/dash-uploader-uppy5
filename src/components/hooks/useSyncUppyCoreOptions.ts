import Uppy from "@uppy/core";
import "@uppy/xhr-upload";
import {useEffect, useRef} from "react";
import {UppyCore} from "../types/Uploader";
import {buildUppyCoreOptions} from "../utils/createUppy";

export const useSyncUppyCoreOptions = (uppy: Uppy, props: UppyCore) => {
  const {
    uploadUrl,
    uploadId,
    autoProceed,
    allowMultipleUploadBatches,
    maxFileSize,
    minFileSize,
    maxTotalFileSize,
    maxNumberOfFiles,
    minNumberOfFiles,
    allowedFileTypes,
  } = props;

  const prevUploadIdRef = useRef(uploadId);
  useEffect(() => {
    if (prevUploadIdRef.current === uploadId) return;
    prevUploadIdRef.current = uploadId;
    uppy.setMeta({uploadId});
  }, [uppy, uploadId]);

  const prevUploadUrlRef = useRef(uploadUrl);
  useEffect(() => {
    if (prevUploadUrlRef.current === uploadUrl) return;
    prevUploadUrlRef.current = uploadUrl;
    uppy.getPlugin("XHRUpload")?.setOptions({endpoint: uploadUrl});
  }, [uppy, uploadUrl]);

  const didMountOptionsRef = useRef(false);
  useEffect(() => {
    if (!didMountOptionsRef.current) {
      didMountOptionsRef.current = true;
      return;
    }

    uppy.setOptions(
      buildUppyCoreOptions({
        autoProceed,
        allowMultipleUploadBatches,
        maxFileSize,
        minFileSize,
        maxTotalFileSize,
        maxNumberOfFiles,
        minNumberOfFiles,
        allowedFileTypes,
      }),
    );
  }, [
    uppy,
    autoProceed,
    allowMultipleUploadBatches,
    maxFileSize,
    minFileSize,
    maxTotalFileSize,
    maxNumberOfFiles,
    minNumberOfFiles,
    allowedFileTypes,
  ]);
};
