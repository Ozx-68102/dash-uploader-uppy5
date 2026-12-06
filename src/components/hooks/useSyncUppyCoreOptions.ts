import Uppy from "@uppy/core";
import "@uppy/xhr-upload";
import {useEffect, useRef} from "react";
import {UppyCore, UppyXHRUpload} from "../types/Uploader";
import {buildUppyCoreOptions} from "../utils/createUppy";

const areHeadersEqual = (a?: Record<string, string>, b?: Record<string, string>): boolean => {
  if (a === b) return true;
  if (!a || !b) return false;
  const aKeys = Object.keys(a);
  const bKeys = Object.keys(b);
  if (aKeys.length !== bKeys.length) return false;
  return aKeys.every((key) => Object.hasOwn(b, key) && a[key] === b[key]);
};

export const useSyncUppyCoreOptions = (uppy: Uppy, props: UppyCore & UppyXHRUpload) => {
  const {
    uploadUrl,
    uploadId,
    timeout,
    headers,
    withCredentials,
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

  const prevXHRRef = useRef({uploadUrl, timeout, headers, withCredentials});
  useEffect(() => {
    const prev = prevXHRRef.current;
    if (
      prev.uploadUrl === uploadUrl &&
      prev.timeout === timeout &&
      prev.withCredentials === withCredentials &&
      areHeadersEqual(prev.headers, headers)
    ) {
      return;
    }
    prevXHRRef.current = {uploadUrl, timeout, headers, withCredentials};
    uppy.getPlugin("XHRUpload")?.setOptions({
      endpoint: uploadUrl,
      timeout: timeout ?? 30_000,
      headers: headers ?? {},
      withCredentials: withCredentials ?? false,
    });
  }, [uppy, uploadUrl, timeout, headers, withCredentials]);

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
