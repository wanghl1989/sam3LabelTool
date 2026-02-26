/**
 * Annotations store - manages annotation state across frames
 */

import type { AnnotationObject, FrameAnnotation } from "@/api/types";
import { defineStore } from "pinia";
import { computed, ref } from "vue";

export const useAnnotationsStore = defineStore("annotations", () => {
  // State: Map of frame_index -> Map of obj_id -> AnnotationObject
  const annotations = ref<Map<number, Map<number, AnnotationObject>>>(
    new Map(),
  );

  // Track all object IDs seen
  const objectIds = ref<Set<number>>(new Set());

  // Track the next available object ID
  const nextObjId = ref(1);

  // Selected annotation for editing: { frameIndex, objId }
  const selectedAnnotation = ref<{ frameIndex: number; objId: number } | null>(
    null,
  );

  // Computed
  const annotatedFrames = computed(() =>
    Array.from(annotations.value.keys()).sort((a, b) => a - b),
  );
  const totalAnnotations = computed(() => {
    let count = 0;
    for (const frameAnns of annotations.value.values()) {
      count += frameAnns.size;
    }
    return count;
  });

  // Get the currently selected annotation object
  const currentSelectedAnnotation = computed(() => {
    if (!selectedAnnotation.value) return null;
    const { frameIndex, objId } = selectedAnnotation.value;
    return getAnnotation(frameIndex, objId) || null;
  });

  // Actions
  function setFrameAnnotation(frameIndex: number, frameAnn: FrameAnnotation) {
    if (!annotations.value.has(frameIndex)) {
      annotations.value.set(frameIndex, new Map());
    }

    const frameMap = annotations.value.get(frameIndex)!;
    for (const obj of frameAnn.objects) {
      frameMap.set(obj.obj_id, obj);
      objectIds.value.add(obj.obj_id);
    }
  }

  function getFrameAnnotations(frameIndex: number): AnnotationObject[] {
    const frameMap = annotations.value.get(frameIndex);
    if (!frameMap) return [];
    return Array.from(frameMap.values());
  }

  function getAnnotation(
    frameIndex: number,
    objId: number,
  ): AnnotationObject | undefined {
    return annotations.value.get(frameIndex)?.get(objId);
  }

  function removeObject(frameIndex: number, objId: number) {
    const frameMap = annotations.value.get(frameIndex);
    if (frameMap) {
      frameMap.delete(objId);
      if (frameMap.size === 0) {
        annotations.value.delete(frameIndex);
      }
    }
    // Clear selection if this was the selected annotation
    if (
      selectedAnnotation.value?.frameIndex === frameIndex &&
      selectedAnnotation.value?.objId === objId
    ) {
      selectedAnnotation.value = null;
    }
  }

  function clearFrame(frameIndex: number) {
    annotations.value.delete(frameIndex);
    if (selectedAnnotation.value?.frameIndex === frameIndex) {
      selectedAnnotation.value = null;
    }
  }

  function clearAll() {
    annotations.value.clear();
    objectIds.value.clear();
    nextObjId.value = 1;
    selectedAnnotation.value = null;
  }

  function generateObjectId(): number {
    const id = nextObjId.value;
    nextObjId.value++;
    return id;
  }

  function getNextObjectId() {
    return nextObjId.value;
  }

  function hasObject(objId: number): boolean {
    return objectIds.value.has(objId);
  }

  function getAllObjectIds(): number[] {
    return Array.from(objectIds.value).sort((a, b) => a - b);
  }

  // Get frames that have a specific object annotated
  function getFramesForObject(objId: number): number[] {
    const frames: number[] = [];
    for (const [frameIdx, frameMap] of annotations.value.entries()) {
      if (frameMap.has(objId)) {
        frames.push(frameIdx);
      }
    }
    return frames.sort((a, b) => a - b);
  }

  // Update annotation for a specific object on a frame
  function updateAnnotation(
    frameIndex: number,
    objId: number,
    updates: Partial<AnnotationObject>,
  ) {
    const frameMap = annotations.value.get(frameIndex);
    if (!frameMap) return;

    const existing = frameMap.get(objId);
    if (existing) {
      frameMap.set(objId, { ...existing, ...updates });
    }
  }

  // Update segment points for an annotation
  function updateSegment(frameIndex: number, objId: number, segment: number[]) {
    updateAnnotation(frameIndex, objId, { segment });
  }

  // Select an annotation for editing
  function selectAnnotation(frameIndex: number, objId: number) {
    selectedAnnotation.value = { frameIndex, objId };
  }

  // Clear the current selection
  function clearSelection() {
    selectedAnnotation.value = null;
  }

  // Update the object ID of the selected annotation
  function updateSelectedObjectId(newObjId: number) {
    if (!selectedAnnotation.value) return;

    const { frameIndex, objId: oldObjId } = selectedAnnotation.value;
    updateObjectId(frameIndex, oldObjId, newObjId);
  }

  // Update the object ID of a specific annotation
  function updateObjectId(
    frameIndex: number,
    oldObjId: number,
    newObjId: number,
  ) {
    const frameMap = annotations.value.get(frameIndex);
    if (!frameMap) return;

    const annotation = frameMap.get(oldObjId);
    if (!annotation) return;

    // Remove from old ID
    frameMap.delete(oldObjId);

    // Add with new ID
    frameMap.set(newObjId, { ...annotation, obj_id: newObjId });

    // Update selection if this was selected
    if (
      selectedAnnotation.value?.frameIndex === frameIndex &&
      selectedAnnotation.value?.objId === oldObjId
    ) {
      selectedAnnotation.value = { frameIndex, objId: newObjId };
    }

    // Update object IDs set
    objectIds.value.add(newObjId);
    if (newObjId >= nextObjId.value) {
      nextObjId.value = newObjId + 1;
    }
  }
  function removeAnnotation(frameIndex: number) {
    if (annotations.value.has(frameIndex)) {
      annotations.value.delete(frameIndex);
      annotations.value.set(frameIndex, new Map());
    }
  }

  // Add a new annotation to a frame
  function addAnnotation(frameIndex: number, annotation: AnnotationObject) {
    if (!annotations.value.has(frameIndex)) {
      annotations.value.set(frameIndex, new Map());
    }
    const frameMap = annotations.value.get(frameIndex)!;
    frameMap.set(annotation.obj_id, annotation);
    objectIds.value.add(annotation.obj_id);

    // Update next object ID if needed
    if (annotation.obj_id >= nextObjId.value) {
      nextObjId.value = annotation.obj_id + 1;
    }
  }

  // Export annotations as plain object for JSON serialization
  function exportAnnotations(): Record<number, AnnotationObject[]> {
    const result: Record<number, AnnotationObject[]> = {};
    for (const [frameIdx, frameMap] of annotations.value.entries()) {
      result[frameIdx] = Array.from(frameMap.values());
    }
    return result;
  }

  // Import annotations from plain object
  function importAnnotations(data: Record<number, AnnotationObject[]>) {
    clearAll();
    for (const [frameIdx, objs] of Object.entries(data)) {
      const frameIndex = parseInt(frameIdx);
      if (!annotations.value.has(frameIndex)) {
        annotations.value.set(frameIndex, new Map());
      }
      const frameMap = annotations.value.get(frameIndex)!;
      for (const obj of objs) {
        frameMap.set(obj.obj_id, obj);
        objectIds.value.add(obj.obj_id);
        if (obj.obj_id >= nextObjId.value) {
          nextObjId.value = obj.obj_id + 1;
        }
      }
    }
  }

  return {
    // State
    annotations,
    objectIds,
    nextObjId,
    selectedAnnotation,
    currentSelectedAnnotation,

    // Computed
    annotatedFrames,
    totalAnnotations,

    // Actions
    setFrameAnnotation,
    getFrameAnnotations,
    getAnnotation,
    removeObject,
    clearFrame,
    clearAll,
    generateObjectId,
    getNextObjectId,
    hasObject,
    getAllObjectIds,
    getFramesForObject,
    updateAnnotation,
    updateSegment,
    selectAnnotation,
    clearSelection,
    updateSelectedObjectId,
    updateObjectId,
    addAnnotation,
    removeAnnotation,
    exportAnnotations,
    importAnnotations,
  };
});
