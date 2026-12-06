import Uppy from "@uppy/core";
import Dashboard from "@uppy/react/dashboard";
import React, {useEffect, useState} from "react";
import Props, {TriggerStatus} from "./types/Uploader";
import {useSetupUppyEventHandlers} from "./hooks/useSetupUppyEventHandlers";
import {useSyncUppyCoreOptions} from "./hooks/useSyncUppyCoreOptions";
import {useHandleClearTrigger} from "./hooks/useHandleClearTrigger";
import {useHandleUploadTrigger} from "./hooks/useHandleUploadTrigger";
import {useHandleRetryTrigger} from "./hooks/useHandleRetryTrigger";
import {useHandleCancelTrigger} from "./hooks/useHandleCancelTrigger";
import createUppyInstance from "./utils/createUppy";
import createStringUnionGuard from "./utils/createStringUnionGuard";
import buildLocaleString from "./utils/buildLocaleString";
import {ensureDashboardLayoutStyle} from "./utils/dashboardLayoutStyle";
import {
  acquireHideDragOverHintStyle,
  releaseHideDragOverHintStyle,
} from "./utils/hideDragOverHintStyle";

import "@uppy/core/css/style.min.css";
import "@uppy/dashboard/css/style.min.css";

const isValidTheme = createStringUnionGuard(["auto", "dark", "light"] as const);
const isValidSelectType = createStringUnionGuard(["files", "folders", "both"] as const);
const isValidThumbnailType = createStringUnionGuard([
  "image/jpeg",
  "image/png",
  "image/webp",
] as const);

/**
 * A dash Component.
 */
const DashUploaderUppy5 = (props: Props) => {
  const [uppy] = useState<Uppy>(() => createUppyInstance(props));

  useSyncUppyCoreOptions(uppy, props);

  useSetupUppyEventHandlers(uppy, {
    uploadId: props.uploadId,
    setProps: props.setProps,
    autoClearOnComplete: props.autoClearOnComplete,
  });

  const setTriggerStatus = (key: string) => (status: TriggerStatus) => {
    if (props.setProps) props.setProps({[key]: status});
  };

  useHandleClearTrigger(
    uppy,
    props.clearTrigger,
    props.clearStatus,
    setTriggerStatus("clearStatus"),
  );
  useHandleUploadTrigger(
    uppy,
    props.uploadTrigger,
    props.uploadStatus,
    props.autoProceed,
    setTriggerStatus("uploadStatus"),
  );
  useHandleRetryTrigger(
    uppy,
    props.retryTrigger,
    props.retryStatus,
    props.autoClearOnComplete,
    setTriggerStatus("retryStatus"),
  );
  useHandleCancelTrigger(
    uppy,
    props.cancelTrigger,
    props.cancelStatus,
    setTriggerStatus("cancelStatus"),
  );

  useEffect(() => {
    ensureDashboardLayoutStyle();
  }, []);

  useEffect(() => {
    const uploaderId = props.id;
    if (!props.hideDragOverHint || !uploaderId) return;

    acquireHideDragOverHintStyle(uploaderId);

    return () => {
      releaseHideDragOverHintStyle(uploaderId);
    };
  }, [props.hideDragOverHint, props.id]);

  return (
    <Dashboard
      id={props.id}
      uppy={uppy}
      style={{
        width: props.size?.width ?? "100%",
        height: props.size?.height ?? "100%",
      }}

      disabled={props.disabled}
      theme={isValidTheme(props.theme) ? props.theme : undefined}
      note={props.note}

      width="100%"
      height="100%"

      locale={buildLocaleString(props.localeString)}

      hideProgressDetails={props.hideProgressDetails}
      hideProgressAfterFinish={props.hideProgressAfterFinish}
      disableThumbnailGenerator={props.disableThumbnailGenerator}
      thumbnailWidth={props.thumbnailWidth ?? undefined}
      thumbnailHeight={props.thumbnailHeight ?? undefined}
      thumbnailType={isValidThumbnailType(props.thumbnailType) ? props.thumbnailType : undefined}
      waitForThumbnailsBeforeUpload={props.waitForThumbnailsBeforeUpload}
      showSelectedFiles={props.showSelectedFiles}
      showRemoveButtonAfterComplete={props.showRemoveButtonAfterComplete}
      singleFileFullScreen={props.singleFileFullScreen}
      showNativePhotoCameraButton={props.showNativePhotoCameraButton}
      showNativeVideoCameraButton={props.showNativeVideoCameraButton}
      fileManagerSelectionType={
        isValidSelectType(props.fileManagerSelectionType)
          ? props.fileManagerSelectionType
          : undefined
      }
      doneButtonHandler={props.disableDoneButton ? null : undefined}

      hideUploadButton={props.hideUploadButton}
      hideRetryButton={props.hideRetryButton}
      hideCancelButton={props.hideCancelButton}
      disableStatusBar={props.disableStatusBar}
      disableInformer={props.disableInformer}
      hidePauseResumeButton={false}
      proudlyDisplayPoweredByUppy={false}
    />
  );
};

export default DashUploaderUppy5;
