# import ast

# import cv2
# import numpy as np
# import pandas as pd


# def draw_border(img, top_left, bottom_right, color=(0, 255, 0), thickness=10, line_length_x=200, line_length_y=200):
#     x1, y1 = top_left
#     x2, y2 = bottom_right

#     cv2.line(img, (x1, y1), (x1, y1 + line_length_y), color, thickness)  #-- top-left
#     cv2.line(img, (x1, y1), (x1 + line_length_x, y1), color, thickness)

#     cv2.line(img, (x1, y2), (x1, y2 - line_length_y), color, thickness)  #-- bottom-left
#     cv2.line(img, (x1, y2), (x1 + line_length_x, y2), color, thickness)

#     cv2.line(img, (x2, y1), (x2 - line_length_x, y1), color, thickness)  #-- top-right
#     cv2.line(img, (x2, y1), (x2, y1 + line_length_y), color, thickness)

#     cv2.line(img, (x2, y2), (x2, y2 - line_length_y), color, thickness)  #-- bottom-right
#     cv2.line(img, (x2, y2), (x2 - line_length_x, y2), color, thickness)

#     return img


# def overlay_license_plates(frame, df_frame, license_plate_dict, frame_width, frame_height):
#     """
#     Overlay car bounding boxes, license plate boxes, and license plate crops + text.

#     Args:
#         frame: Current video frame (numpy array)
#         df_frame: DataFrame containing rows for this frame
#         license_plate_dict: Dictionary mapping car_id -> {'license_crop', 'license_plate_number'}
#         frame_width: Width of the frame
#         frame_height: Height of the frame
#     """
#     for idx in range(len(df_frame)):
#         row = df_frame.iloc[idx]

#         # --- Draw car bounding box ---
#         car_bbox_str = row['car_bbox']
#         car_bbox = [float(x) for x in car_bbox_str.strip('[]').split()]
#         car_x1, car_y1, car_x2, car_y2 = [int(car_bbox[i]) for i in range(4)]
#         draw_border(frame, (car_x1, car_y1), (car_x2, car_y2), color=(0, 255, 0), thickness=25,
#                     line_length_x=200, line_length_y=200)

#         # --- Draw license plate rectangle ---
#         plate_bbox_str = row['license_plate_bbox']
#         plate_bbox = [float(x) for x in plate_bbox_str.strip('[]').split()]
#         x1, y1, x2, y2 = [int(plate_bbox[i]) for i in range(4)]
#         cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 0, 255), 12)

#         # --- Crop and resize license plate from stored crop ---
#         lp_info = license_plate_dict[row['car_id']]
#         license_crop = lp_info['license_crop']
#         if license_crop is None:
#             continue  # skip if crop missing
#         H, W = license_crop.shape[:2]

#         try:
#             # --- Determine overlay coordinates ---
#             top_y = max(0, car_y1 - H - 100)
#             bottom_y = max(0, car_y1 - 100)
#             left_x = max(0, (car_x1 + car_x2 - W) // 2)
#             right_x = min(frame_width, (car_x1 + car_x2 + W) // 2)

#             # --- Determine corresponding region in license_crop ---
#             crop_top = 0 if car_y1 - H - 100 >= 0 else H - (bottom_y - top_y)
#             crop_bottom = H
#             crop_left = 0
#             crop_right = right_x - left_x

#             # Overlay the license plate crop
#             frame[top_y:bottom_y, left_x:right_x] = license_crop[crop_top:crop_bottom, crop_left:crop_right]

#             # Optional: white background above for text
#             frame[max(0, top_y-150):top_y, left_x:right_x] = 255

#             # Draw the license plate number text
#             text = lp_info['license_plate_number']
#             (text_width, text_height), _ = cv2.getTextSize(text, cv2.FONT_HERSHEY_SIMPLEX, 4.3, 17)
#             text_x = left_x + (right_x - left_x - text_width) // 2
#             text_y = top_y - 70 + text_height // 2

#             cv2.putText(frame, text, (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX,
#                         4.3, (0, 0, 0), 17)

#         except Exception as e:
#             print("Overlay skipped for car", row['car_id'], e)

#     return frame


# results = pd.read_csv('./test_interpolated.csv')

# # load video
# video_path = './tests/videos/ken_cars_passing2.MOV'
# cap = cv2.VideoCapture(video_path)

# fourcc = cv2.VideoWriter_fourcc(*'mp4v')  # Specify the codec
# fps = cap.get(cv2.CAP_PROP_FPS)
# width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
# height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
# out = cv2.VideoWriter('./out.mp4', fourcc, fps, (width, height))

# license_plate = {}

# for car_id in np.unique(results['car_id']):
#     max_ = np.amax(results[results['car_id'] == car_id]['license_number_score'])
#     license_plate[car_id] = {'license_crop': None,
#                              'license_plate_number': results[(results['car_id'] == car_id) &
#                                                              (results['license_number_score'] == max_)]['license_number'].iloc[0]}
#     cap.set(cv2.CAP_PROP_POS_FRAMES, results[(results['car_id'] == car_id) &
#                                              (results['license_number_score'] == max_)]['frame_nmr'].iloc[0])
#     ret, frame = cap.read()

#     x1, y1, x2, y2 = ast.literal_eval(results[(results['car_id'] == car_id) &
#                                               (results['license_number_score'] == max_)]['license_plate_bbox'].iloc[0].replace('[ ', '[').replace('   ', ' ').replace('  ', ' ').replace(' ', ','))

#     license_crop = frame[int(y1):int(y2), int(x1):int(x2), :]
#     license_crop = cv2.resize(license_crop, (int((x2 - x1) * 400 / (y2 - y1)), 400))

#     license_plate[car_id]['license_crop'] = license_crop


# frame_nmr = -1

# cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

# # read frames
# ret = True

# while ret:
#     ret, frame = cap.read()
#     frame_nmr += 1
#     if ret:
#         df_ = results[results['frame_nmr'] == frame_nmr]
        

#         frame = overlay_license_plates(frame, df_, license_plate, width, height)
        
#         # for row_indx in range(len(df_)):
#         #     # draw car
#         #     car_x1, car_y1, car_x2, car_y2 = ast.literal_eval(df_.iloc[row_indx]['car_bbox'].replace('[ ', '[').replace('   ', ' ').replace('  ', ' ').replace(' ', ','))
#         #     draw_border(frame, (int(car_x1), int(car_y1)), (int(car_x2), int(car_y2)), (0, 255, 0), 25,
#         #                 line_length_x=200, line_length_y=200)

#         #     # draw license plate
#         #     x1, y1, x2, y2 = ast.literal_eval(df_.iloc[row_indx]['license_plate_bbox'].replace('[ ', '[').replace('   ', ' ').replace('  ', ' ').replace(' ', ','))
#         #     cv2.rectangle(frame, (int(x1), int(y1)), (int(x2), int(y2)), (0, 0, 255), 12)

#         #     # crop license plate
#         #     license_crop = license_plate[df_.iloc[row_indx]['car_id']]['license_crop']

#         #     H, W, _ = license_crop.shape


#         #     try:
#         #         # --- Safe overlay of license plate ---
#         #         top_y = max(0, int(car_y1) - H - 100)
#         #         bottom_y = max(0, int(car_y1) - 100)
#         #         left_x = max(0, int((car_x2 + car_x1 - W) / 2))
#         #         right_x = min(width, int((car_x2 + car_x1 + W) / 2))

#         #         # Corresponding region in license_crop
#         #         crop_top = 0 if int(car_y1) - H - 100 >= 0 else H - (bottom_y - top_y)
#         #         crop_bottom = H
#         #         crop_left = 0
#         #         crop_right = right_x - left_x

#         #         frame[top_y:bottom_y, left_x:right_x, :] = license_crop[crop_top:crop_bottom, crop_left:crop_right, :]

#         #         # Optional: draw white box behind text
#         #         frame[max(0, top_y-150):top_y, left_x:right_x, :] = 255

#         #         # Draw text
#         #         (text_width, text_height), _ = cv2.getTextSize(
#         #             license_plate[df_.iloc[row_indx]['car_id']]['license_plate_number'],
#         #             cv2.FONT_HERSHEY_SIMPLEX,
#         #             4.3,
#         #             17)

#         #         cv2.putText(frame,
#         #                     license_plate[df_.iloc[row_indx]['car_id']]['license_plate_number'],
#         #                     (left_x + (right_x-left_x-text_width)//2, top_y - 70 + text_height//2),
#         #                     cv2.FONT_HERSHEY_SIMPLEX,
#         #                     4.3,
#         #                     (0, 0, 0),
#         #                     17)


#         #-----------------------------------=======--------------------------------------

#         #     except Exception as e:
#         #         print("Overlay skipped for car", df_.iloc[row_indx]['car_id'], e)

#             # try:
#             #     frame[int(car_y1) - H - 100:int(car_y1) - 100,
#             #           int((car_x2 + car_x1 - W) / 2):int((car_x2 + car_x1 + W) / 2), :] = license_crop

#             #     frame[int(car_y1) - H - 400:int(car_y1) - H - 100,
#             #           int((car_x2 + car_x1 - W) / 2):int((car_x2 + car_x1 + W) / 2), :] = (255, 255, 255)

#             #     (text_width, text_height), _ = cv2.getTextSize(
#             #         license_plate[df_.iloc[row_indx]['car_id']]['license_plate_number'],
#             #         cv2.FONT_HERSHEY_SIMPLEX,
#             #         4.3,
#             #         17)

#             #     cv2.putText(frame,
#             #                 license_plate[df_.iloc[row_indx]['car_id']]['license_plate_number'],
#             #                 (int((car_x2 + car_x1 - text_width) / 2), int(car_y1 - H - 250 + (text_height / 2))),
#             #                 cv2.FONT_HERSHEY_SIMPLEX,
#             #                 4.3,
#             #                 (0, 0, 0),
#             #                 17)

#             # except:
#             #     pass

#         out.write(frame)
#         frame = cv2.resize(frame, (1280, 720))

#         # cv2.imshow('frame', frame)
#         # cv2.waitKey(0)

# out.release()
# cap.release()



import cv2
import numpy as np
import pandas as pd

def parse_bbox_str(bbox_str):
    """
    Parse a PaddleOCR-style bbox string like:
      "[310.4894714355469 1045.4693603515625 380.0717 1072.1848]"
    Returns floats [x1, y1, x2, y2]
    """
    # remove brackets, split on whitespace, filter out empty tokens
    tokens = bbox_str.strip().lstrip('[').rstrip(']').split()
    return [float(t) for t in tokens]

def safe_int(v, floor=0):
    return max(floor, int(round(v)))

# -----------------------------
# Build license_plate dict (safe)
# -----------------------------
results = pd.read_csv('./test_interpolated.csv')

# prepare capture
video_path = './tests/videos/ken_cars_passing2.MOV'
cap = cv2.VideoCapture(video_path)
fps = cap.get(cv2.CAP_PROP_FPS)
width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

license_plate = {}

for car_id in np.unique(results['car_id']):
    # choose row with max license_number_score for that car
    car_rows = results[results['car_id'] == car_id]
    max_idx = car_rows['license_number_score'].idxmax()
    best_row = results.loc[max_idx]

    # parse plate bbox and clamp to frame
    plate_bbox = parse_bbox_str(best_row['license_plate_bbox'])
    x1, y1, x2, y2 = [safe_int(v) for v in plate_bbox]
    x1 = max(0, min(width-1, x1))
    x2 = max(0, min(width, x2))
    y1 = max(0, min(height-1, y1))
    y2 = max(0, min(height, y2))

    # seek to frame and read
    frame_no = int(best_row['frame_nmr'])
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_no)
    ret, frame_at_best = cap.read()
    if not ret:
        # fallback: store None and continue
        license_plate[car_id] = {'license_crop': None,
                                 'license_plate_number': best_row['license_number']}
        continue

    # safe crop (ensure non-empty)
    if y2 <= y1 or x2 <= x1:
        license_crop = None
    else:
        license_crop = frame_at_best[y1:y2, x1:x2].copy()
        # If crop is tiny, skip
        h, w = license_crop.shape[:2]
        if h < 5 or w < 5:
            license_crop = None
        else:
            # normalize crop height to 400 px (same as your original)
            new_h = 400
            new_w = max(1, int(w * new_h / h))
            license_crop = cv2.resize(license_crop, (new_w, new_h))

    license_plate[car_id] = {
        'license_crop': license_crop,
        'license_plate_number': str(best_row['license_number'])
    }

# reset capture to start
cap.set(cv2.CAP_PROP_POS_FRAMES, 0)

# -----------------------------
# Overlay function (drop-in)
# -----------------------------
def overlay_license_plates_on_frame(frame, df_frame, license_plate_dict, frame_w, frame_h):
    """
    Draw car bbox, plate bbox and overlay a scaled license_crop above car.
    df_frame: DataFrame rows for current frame
    """
    for idx in range(len(df_frame)):
        row = df_frame.iloc[idx]

        # parse and draw car bbox
        car_bbox = parse_bbox_str(row['car_bbox'])
        car_x1, car_y1, car_x2, car_y2 = [safe_int(v) for v in car_bbox]
        # clip to frame
        car_x1, car_x2 = max(0, car_x1), min(frame_w-1, car_x2)
        car_y1, car_y2 = max(0, car_y1), min(frame_h-1, car_y2)

        # draw decorative border around car (your original function)
        try:
            draw_border(frame, (car_x1, car_y1), (car_x2, car_y2), color=(0,255,0), thickness=25,
                        line_length_x=200, line_length_y=200)
        except Exception:
            # fallback to rectangle if draw_border misbehaves
            cv2.rectangle(frame, (car_x1, car_y1), (car_x2, car_y2), (0,255,0), 4)

        # parse and draw plate bbox
        plate_bbox = parse_bbox_str(row['license_plate_bbox'])
        px1, py1, px2, py2 = [safe_int(v) for v in plate_bbox]
        px1, px2 = max(0, px1), min(frame_w-1, px2)
        py1, py2 = max(0, py1), min(frame_h-1, py2)
        cv2.rectangle(frame, (px1, py1), (px2, py2), (0,0,255), 8)

        # get stored crop & plate text
        car_id = row['car_id']
        lp_info = license_plate_dict.get(car_id, None)
        if lp_info is None:
            continue
        license_crop = lp_info['license_crop']
        plate_text = lp_info['license_plate_number']

        if license_crop is None:
            # optionally draw text only
            try:
                (tw, th), _ = cv2.getTextSize(plate_text, cv2.FONT_HERSHEY_SIMPLEX, 2.0, 4)
                tx = car_x1 + max(0, (car_x2-car_x1 - tw)//2)
                ty = max(0, car_y1 - 10)
                cv2.putText(frame, plate_text, (tx, ty), cv2.FONT_HERSHEY_SIMPLEX, 2.0, (0,0,0), 4)
            except Exception:
                pass
            continue

        # compute overlay width: prefer plate crop width but cap to car bbox width * 0.95
        crop_h, crop_w = license_crop.shape[:2]
        max_overlay_w = max(50, int((car_x2 - car_x1) * 0.95))
        overlay_w = min(crop_w, max_overlay_w)
        # scale overlay height to maintain aspect ratio
        overlay_h = max(20, int(crop_h * (overlay_w / crop_w)))

        # If overlay height is larger than available space above car, scale down
        available_space_above = car_y1 - 10  # leave small margin
        if overlay_h > available_space_above:
            scale = (available_space_above) / overlay_h
            overlay_h = max(20, int(overlay_h * scale))
            overlay_w = max(20, int(overlay_w * scale))

        # center overlay horizontally above car
        left_x = int((car_x1 + car_x2 - overlay_w) // 2)
        right_x = left_x + overlay_w
        top_y = max(0, car_y1 - overlay_h - 10)
        bottom_y = top_y + overlay_h

        # clip overlay coords
        left_x_clipped = max(0, left_x)
        right_x_clipped = min(frame_w, right_x)
        top_y_clipped = max(0, top_y)
        bottom_y_clipped = min(frame_h, bottom_y)

        # corresponding crop region (in case of clipping)
        sx = 0 if left_x_clipped == left_x else (left_x_clipped - left_x)
        sy = 0 if top_y_clipped == top_y else (top_y_clipped - top_y)
        ex = sx + (right_x_clipped - left_x_clipped)
        ey = sy + (bottom_y_clipped - top_y_clipped)

        # convert to int and ensure in bounds of license_crop
        sx, sy, ex, ey = map(int, [sx, sy, ex, ey])
        ex = min(ex, crop_w)
        ey = min(ey, crop_h)
        if ex <= sx or ey <= sy:
            continue

        # resize the relevant crop portion to target overlay size
        crop_portion = license_crop[sy:ey, sx:ex]
        try:
            crop_resized = cv2.resize(crop_portion, (right_x_clipped - left_x_clipped, bottom_y_clipped - top_y_clipped))
            # overlay (simple replace). If you want transparency, use alpha blending here.
            frame[top_y_clipped:bottom_y_clipped, left_x_clipped:right_x_clipped] = crop_resized
        except Exception:
            continue

        # draw white background strip for text just above overlay (if space)
        text_bg_top = max(0, top_y_clipped - 60)
        text_bg_bottom = top_y_clipped
        if text_bg_bottom - text_bg_top > 0:
            frame[text_bg_top:text_bg_bottom, left_x_clipped:right_x_clipped] = 255

        # draw plate text centered in white strip
        try:
            font_scale = 1.6
            thickness = 3
            (text_w, text_h), _ = cv2.getTextSize(plate_text, cv2.FONT_HERSHEY_SIMPLEX, font_scale, thickness)
            tx = left_x_clipped + max(0, (right_x_clipped - left_x_clipped - text_w)//2)
            ty = text_bg_top + max(text_h, (text_bg_bottom - text_bg_top + text_h)//2)
            cv2.putText(frame, plate_text, (tx, ty), cv2.FONT_HERSHEY_SIMPLEX, font_scale, (0,0,0), thickness)
        except Exception:
            pass

    return frame

# -----------------------------
# Main loop (replace your while loop)
# -----------------------------
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter('./out.mp4', fourcc, fps, (width, height))

frame_nmr = -1
cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
ret = True

while ret:
    ret, frame = cap.read()
    frame_nmr += 1
    if not ret:
        break

    df_frame = results[results['frame_nmr'] == frame_nmr]
    frame = overlay_license_plates_on_frame(frame, df_frame, license_plate, width, height)

    out.write(frame)

out.release()
cap.release()