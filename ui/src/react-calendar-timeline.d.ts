// SPDX-License-Identifier: Apache-2.0
declare module "react-calendar-timeline" {
  import type { Component } from "react";
  import type { Moment } from "moment";

  interface TimelineGroup {
    id: string | number;
    title: string;
    [key: string]: unknown;
  }

  interface TimelineItem {
    id: string | number;
    group: string | number;
    title: string;
    start_time: Moment;
    end_time: Moment;
    itemProps?: Record<string, unknown>;
    [key: string]: unknown;
  }

  interface TimelineProps {
    groups: TimelineGroup[];
    items: TimelineItem[];
    defaultTimeStart?: Moment;
    defaultTimeEnd?: Moment;
    visibleTimeStart?: number;
    visibleTimeEnd?: number;
    canMove?: boolean;
    canResize?: boolean;
    canChangeGroup?: boolean;
    lineHeight?: number;
    itemHeightRatio?: number;
    onItemSelect?: (itemId: string | number, e: unknown, time: number) => void;
    onTimeChange?: (
      visibleTimeStart: number,
      visibleTimeEnd: number,
      updateScrollCanvas: (start: number, end: number) => void,
    ) => void;
    [key: string]: unknown;
  }

  export default class ReactCalendarTimeline extends Component<TimelineProps> {}
}

declare module "react-calendar-timeline/lib/Timeline.css" {}
