
from ultralytics import YOLO
import cv2

from sort.sort import *
from util import get_car, read_license_plate, write_csv




results = {}

motion_tracker = Sort() 


#Loading models

# nano pretrained model to detect cars

vehicles = [2, 3, 5, 7] #class 2 is car, class 3 is motorcycle, class 5 is bus, class 7 is truck
coco_model = YOLO("yolov8n.pt")

# custom trained model to detect licence plates(from the one we recently trained)
licence_detector = YOLO("runs/detect/train/weights/best.pt")



#Load video
cap = cv2.VideoCapture("./tests/videos/ken_cars_passing2.MOV")

#read frames
frame_nmr= -1
ret = True

while ret:
    frame_nmr += 1
    ret, frame = cap.read()
    if ret and frame is not None:

        #shorten frames for testing
        # if frame_nmr > 370:
        #     break


        results[frame_nmr] = {}

        detections = coco_model(frame)[0]

        vehicles_detected = []




        for detection in detections.boxes.data.tolist():
           
           # test detection print(detection)

            x1, y1, x2, y2, score, class_id = detection

            if int(class_id) in vehicles:
                vehicles_detected.append([x1, y1, x2, y2, score])

            
        # track vehicles    
        if len(vehicles_detected) > 0:
            tracked_ids = motion_tracker.update(np.array(vehicles_detected))
        else:
            tracked_ids = np.empty((0, 5))


        
        
        
        # detect license plate
        license_plates = licence_detector(frame)[0]

        for lp in license_plates.boxes.data.tolist():
            lx1, ly1, lx2, ly2, lscore, lclass_id = lp   

            # assign license plate to vehicle
            xcar1, ycar1, xcar2, ycar2, car_id = get_car(lp, tracked_ids)

            if car_id != -1:
                # crop license plate
                license_plate_crop = frame[int(ly1):int(ly2), int(lx1):int(lx2)]

                if license_plate_crop.size == 0:
                    continue  # skip empty crops

                # preprocess the plate
                license_plate_crop_gray = cv2.cvtColor(license_plate_crop, cv2.COLOR_BGR2GRAY)
                _, license_plate_crop_thresh = cv2.threshold(license_plate_crop_gray, 64, 255, cv2.THRESH_BINARY_INV)

                # convert grayscale thresholded image back to 3-channel for PaddleOCR
                license_plate_crop_color = cv2.cvtColor(license_plate_crop_thresh, cv2.COLOR_GRAY2BGR)

                # read license plate number
                license_plate_text, license_plate_score = read_license_plate(license_plate_crop_color)

                print("==============/////================")
                print(license_plate_text, license_plate_score)

                if license_plate_text is not None:
                    results[frame_nmr][car_id] = {'car': {'bbox': [xcar1, ycar1, xcar2, ycar2]},
                                                'license_plate': {'bbox': [lx1, ly1, lx2, ly2],
                                                                    'text': license_plate_text,
                                                                    'text_score': license_plate_score,
                                                                     'bbox_score': lscore}} 



# write results
write_csv(results, './output.csv')





        # for lp in license_plates.boxes.data.tolist():
        #     lx1, ly1, lx2, ly2, lscore, lclass_id = lp   


        #     # assinging license plate to vehicle
        #     xcar1, ycar1, xcar2, ycar2, car_id = get_car(lp, tracked_ids)


        #     if car_id != -1:

        #         # crop license plate
        #         license_plate_crop = frame[ int(ly1):int(ly2), int(lx1):int(lx2),  ]

        #         # process license plate
        #         license_plate_crop_gray = cv2.cvtColor(license_plate_crop, cv2.COLOR_BGR2GRAY)
        #         _, license_plate_crop_thresh = cv2.threshold(license_plate_crop_gray, 64, 255, cv2.THRESH_BINARY_INV)


        #         # test image crop
        #             # cv2.imshow('original_crop', license_plate_crop)
        #             # cv2.imshow('threshold_crop', license_plate_crop_thresh)

        #             # cv2.waitKey(0)



        #         # read license plate number

        #         license_plate_text, license_plate_score = read_license_plate(license_plate_crop_thresh)


        #         print("==============/////================")






        #         print( license_plate_text, license_plate_score)

                # if license_plate_text is not None:
                #     results[frame_nmr][car_id] = {'car': {'bbox': [xcar1, ycar1, xcar2, ycar2]},
                #                                 'license_plate': {'bbox': [lx1, ly1, lx2, ly2],
                #                                                     'text': license_plate_text,
                #                                                     'text_score': license_plate_score,
                #                                                     'bbox_score': lscore}} 

# write results
# write_csv(results, './output.csv')


    #Detect cars
    # car_results = coco_model.predict(source=frame, conf=0.5, classes=[2, 3, 5, 7], stream=True) #class 2 is car, class 3 is motorcycle, class 5 is bus, class 7 is truck





    # for r in car_results:
    #     boxes = r.boxes
    #     for box in boxes:
    #         #bounding box
    #         x1, y1, x2, y2 = map(int, box.xyxy[0])
    #         cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)

    #         #Crop car from frame
    #         car_crop = frame[y1:y2, x1:x2]

    #         #Detect licence plate in the cropped car image
    #         lp_results = licence_detector.predict(source=car_crop, conf=0.5, stream=True)

    #         for lr in lp_results:
    #             lp_boxes = lr.boxes
    #             for lp_box in lp_boxes:
    #                 #bounding box for licence plate
    #                 lx1, ly1, lx2, ly2 = map(int, lp_box.xyxy[0])
    #                 cv2.rectangle(car_crop, (lx1, ly1), (lx2, ly2), (255, 0, 0), 2)

    #                 #Crop licence plate from car crop
    #                 licence_plate_crop = car_crop[ly1:ly2, lx1:lx2]

    #                 #Here you can add the function to read the licence plate using OCR

    # #Display the frame with detections
    # cv2.imshow("Frame", frame)
    # if cv2.waitKey(1) & 0xFF == ord('q'):
    #     break