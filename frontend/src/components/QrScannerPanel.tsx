"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import jsQR from "jsqr";
import { Camera, CameraOff, ImageUp, QrCode } from "lucide-react";
import { useLanguage } from "@/lib/i18n";

interface QrScannerPanelProps {
  onDecoded: (rawPayload: string) => void;
}

export function QrScannerPanel({ onDecoded }: QrScannerPanelProps) {
  const { t } = useLanguage();
  const [cameraActive, setCameraActive] = useState(false);
  const [scanError, setScanError] = useState<string | null>(null);
  const [scanStatus, setScanStatus] = useState<string | null>(null);

  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const rafRef = useRef<number | null>(null);

  const stopCamera = useCallback(() => {
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    if (streamRef.current) {
      streamRef.current.getTracks().forEach((track) => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setCameraActive(false);
  }, []);

  useEffect(() => {
    return () => {
      stopCamera();
    };
  }, [stopCamera]);

  const scanFrame = useCallback(() => {
    const video = videoRef.current;
    const canvas = canvasRef.current;
    if (!video || !canvas || !streamRef.current) return;

    if (video.readyState === video.HAVE_ENOUGH_DATA && video.videoWidth > 0 && video.videoHeight > 0) {
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext("2d", { willReadFrequently: true });
      if (ctx) {
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);
        const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const decoded = jsQR(imageData.data, imageData.width, imageData.height);
        if (decoded?.data) {
          stopCamera();
          setScanStatus(t.qrDecodedCameraMsg);
          onDecoded(decoded.data);
          return;
        }
      }
    }

    rafRef.current = requestAnimationFrame(scanFrame);
  }, [onDecoded, stopCamera, t.qrDecodedCameraMsg]);

  const startCamera = async () => {
    setScanError(null);
    setScanStatus(null);
    if (typeof navigator === "undefined" || !navigator.mediaDevices?.getUserMedia) {
      setScanError(t.qrCameraUnavailableErr);
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({
        video: { facingMode: { ideal: "environment" } },
        audio: false,
      });
      streamRef.current = stream;
      setCameraActive(true);
      setScanStatus(t.qrCameraPromptMsg);
      // Wait one tick for video element mount
      requestAnimationFrame(() => {
        if (videoRef.current && streamRef.current) {
          videoRef.current.srcObject = streamRef.current;
          videoRef.current.play().catch(() => {});
          rafRef.current = requestAnimationFrame(scanFrame);
        }
      });
    } catch (err) {
      stopCamera();
      const name = err instanceof Error ? err.name : "";
      if (name === "NotAllowedError" || name === "PermissionDeniedError") {
        setScanError(t.qrCameraDeniedErr);
      } else {
        setScanError(t.qrCameraNotFoundErr);
      }
    }
  };

  const handleImageUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    setScanError(null);
    setScanStatus(null);
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file) return;

    try {
      const objectUrl = URL.createObjectURL(file);
      try {
        const img = await new Promise<HTMLImageElement>((resolve, reject) => {
          const el = new Image();
          el.onload = () => resolve(el);
          el.onerror = () => reject(new Error("Could not load selected image file."));
          el.src = objectUrl;
        });

        const canvas = canvasRef.current || document.createElement("canvas");
        canvas.width = img.naturalWidth || img.width;
        canvas.height = img.naturalHeight || img.height;
        const ctx = canvas.getContext("2d", { willReadFrequently: true });
        if (!ctx) {
          throw new Error("Browser canvas 2D context is unavailable.");
        }
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        const imageData = ctx.getImageData(0, 0, canvas.width, canvas.height);
        const decoded = jsQR(imageData.data, imageData.width, imageData.height);
        if (!decoded?.data) {
          setScanError(t.qrNoCodeInImageErr);
          return;
        }
        setScanStatus(`QR code decoded from ${file.name}.`);
        onDecoded(decoded.data);
      } finally {
        URL.revokeObjectURL(objectUrl);
      }
    } catch (err) {
      setScanError(err instanceof Error ? err.message : "Failed to decode QR image.");
    }
  };

  return (
    <div className="mt-3 grid gap-3 rounded-xl border border-dashed border-slate-300 bg-white/90 p-3.5 sm:grid-cols-12 sm:items-center">
      <div className="flex flex-wrap items-center gap-2 sm:col-span-7">
        {!cameraActive ? (
          <button
            type="button"
            onClick={startCamera}
            className="inline-flex items-center gap-1.5 rounded-xl border border-teal-600/30 bg-teal-50/70 px-3.5 py-2 text-xs font-semibold text-teal-800 transition hover:bg-teal-100"
          >
            <Camera className="h-3.5 w-3.5 text-teal-700" />
            {t.qrScanCameraBtn}
          </button>
        ) : (
          <button
            type="button"
            onClick={stopCamera}
            className="inline-flex items-center gap-1.5 rounded-xl border border-rose-300 bg-rose-50 px-3.5 py-2 text-xs font-semibold text-rose-700 transition hover:bg-rose-100"
          >
            <CameraOff className="h-3.5 w-3.5" />
            {t.qrStopCameraBtn}
          </button>
        )}

        <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-xl border border-slate-300 bg-white px-3.5 py-2 text-xs font-semibold text-[#0A2540] transition hover:border-teal-500 hover:text-teal-700">
          <ImageUp className="h-3.5 w-3.5 text-teal-600" />
          {t.qrUploadImageBtn}
          <input
            type="file"
            accept="image/png,image/jpeg,image/webp"
            onChange={handleImageUpload}
            className="sr-only"
          />
        </label>
      </div>

      <div className="flex items-start gap-2 rounded-lg bg-slate-50 px-3 py-2 text-[11px] leading-snug text-slate-600 sm:col-span-5">
        <QrCode className="mt-0.5 h-3.5 w-3.5 shrink-0 text-teal-600" />
        <span>{t.qrLocalDecodeNote}</span>
      </div>

      {cameraActive && (
        <div className="overflow-hidden rounded-xl border-2 border-teal-400 bg-black/90 max-w-sm sm:col-span-12">
          <video ref={videoRef} playsInline muted className="w-full h-auto" />
        </div>
      )}

      <canvas ref={canvasRef} className="hidden" />

      {scanStatus && (
        <div className="text-xs font-medium text-teal-700 sm:col-span-12">{scanStatus}</div>
      )}

      {scanError && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-900 sm:col-span-12">
          {scanError}
        </div>
      )}
    </div>
  );
}
