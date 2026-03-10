# import streamlit as st
# import cv2
# import numpy as np
# import tempfile
# import os
# from pathlib import Path
# import time
# import pandas as pd
# from PIL import Image
# import io
# import zipfile

# # Import your existing modules
# from ultralytics import YOLO
# from sort.sort import *
# from util import get_car, read_license_plate, write_csv
# import sys

# # Page configuration
# st.set_page_config(
#     page_title="Automatic License Plate Recognition",
#     page_icon="🚗",
#     layout="wide"
# )

# # Custom CSS
# st.markdown("""
#     <style>
#     .stApp {
#         background-color: #f5f5f5;
#     }
#     .main-header {
#         background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
#         padding: 20px;
#         border-radius: 10px;
#         color: white;
#         text-align: center;
#         margin-bottom: 30px;
#     }
#     .success-box {
#         background-color: #d4edda;
#         color: #155724;
#         padding: 15px;
#         border-radius: 5px;
#         margin: 10px 0;
#     }
#     .info-box {
#         background-color: #cce5ff;
#         color: #004085;
#         padding: 15px;
#         border-radius: 5px;
#         margin: 10px 0;
#     }
#     .stats-card {
#         background-color: white;
#         padding: 20px;
#         border-radius: 10px;
#         box-shadow: 0 2px 4px rgba(0,0,0,0.1);
#         margin: 10px 0;
#     }
#     </style>
# """, unsafe_allow_html=True)

# # Initialize session state
# if 'processing_complete' not in st.session_state:
#     st.session_state.processing_complete = False
# if 'results_df' not in st.session_state:
#     st.session_state.results_df = None
# if 'output_video' not in st.session_state:
#     st.session_state.output_video = None

# @st.cache_resource
# def load_models():
#     """Load YOLO models (cached)"""
#     vehicles = [2, 3, 5, 7]  # car, motorcycle, bus, truck
#     coco_model = YOLO("yolov8n.pt")
#     license_detector = YOLO("runs/detect/train/weights/best.pt")
#     return coco_model, license_detector, vehicles

# def process_video(video_path, progress_bar, status_text):
#     """Process video with ALPR"""
    
#     # Load models
#     coco_model, license_detector, vehicles = load_models()
    
#     # Initialize tracker
#     motion_tracker = Sort()
    
#     # Results dictionary
#     results = {}
    
#     # Load video
#     cap = cv2.VideoCapture(video_path)
    
#     # Get video properties for output
#     fps = int(cap.get(cv2.CAP_PROP_FPS))
#     width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
#     height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
#     total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
#     # Create output video writer
#     temp_output = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
#     output_path = temp_output.name
#     fourcc = cv2.VideoWriter_fourcc(*'mp4v')
#     out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
#     frame_nmr = -1
#     ret = True
    
#     while ret:
#         frame_nmr += 1
#         ret, frame = cap.read()
        
#         # Update progress
#         progress = (frame_nmr + 1) / total_frames
#         progress_bar.progress(progress)
#         status_text.text(f"Processing frame {frame_nmr + 1}/{total_frames}")
        
#         if ret and frame is not None:
#             results[frame_nmr] = {}
            
#             # Detect vehicles
#             detections = coco_model(frame)[0]
#             vehicles_detected = []
            
#             for detection in detections.boxes.data.tolist():
#                 x1, y1, x2, y2, score, class_id = detection
#                 if int(class_id) in vehicles:
#                     vehicles_detected.append([x1, y1, x2, y2, score])
            
#             # Track vehicles
#             if len(vehicles_detected) > 0:
#                 tracked_ids = motion_tracker.update(np.array(vehicles_detected))
#             else:
#                 tracked_ids = np.empty((0, 5))
            
#             # Detect license plates
#             license_plates = license_detector(frame)[0]
            
#             for lp in license_plates.boxes.data.tolist():
#                 lx1, ly1, lx2, ly2, lscore, lclass_id = lp
                
#                 # Assign license plate to vehicle
#                 xcar1, ycar1, xcar2, ycar2, car_id = get_car(lp, tracked_ids)
                
#                 if car_id != -1:
#                     # Crop license plate
#                     license_plate_crop = frame[int(ly1):int(ly2), int(lx1):int(lx2)]
                    
#                     if license_plate_crop.size == 0:
#                         continue
                    
#                     # Preprocess plate
#                     license_plate_crop_gray = cv2.cvtColor(license_plate_crop, cv2.COLOR_BGR2GRAY)
#                     _, license_plate_crop_thresh = cv2.threshold(license_plate_crop_gray, 64, 255, cv2.THRESH_BINARY_INV)
#                     license_plate_crop_color = cv2.cvtColor(license_plate_crop_thresh, cv2.COLOR_GRAY2BGR)
                    
#                     # Read plate text
#                     license_plate_text, license_plate_score = read_license_plate(license_plate_crop_color)
                    
#                     if license_plate_text is not None:
#                         results[frame_nmr][car_id] = {
#                             'car': {'bbox': [xcar1, ycar1, xcar2, ycar2]},
#                             'license_plate': {
#                                 'bbox': [lx1, ly1, lx2, ly2],
#                                 'text': license_plate_text,
#                                 'text_score': license_plate_score,
#                                 'bbox_score': lscore
#                             }
#                         }
                        
#                         # Draw on frame
#                         # Car bbox
#                         cv2.rectangle(frame, (int(xcar1), int(ycar1)), (int(xcar2), int(ycar2)), (0, 255, 0), 2)
#                         # Plate bbox
#                         cv2.rectangle(frame, (int(lx1), int(ly1)), (int(lx2), int(ly2)), (0, 0, 255), 2)
#                         # Plate text
#                         cv2.putText(frame, license_plate_text, (int(lx1), int(ly1)-10),
#                                   cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
            
#             out.write(frame)
    
#     cap.release()
#     out.release()
    
#     # Write CSV results
#     csv_path = tempfile.NamedTemporaryFile(delete=False, suffix='.csv').name
#     write_csv(results, csv_path)
    
#     return output_path, csv_path, results

# def main():
#     # Header
#     st.markdown('<div class="main-header">', unsafe_allow_html=True)
#     st.title("🚗 Automatic License Plate Recognition System")
#     st.markdown("Upload a video to detect and recognize license plates automatically")
#     st.markdown('</div>', unsafe_allow_html=True)
    
#     # Sidebar
#     with st.sidebar:
#         st.header("⚙️ Settings")
        
#         # Video upload
#         uploaded_file = st.file_uploader(
#             "Upload Video",
#             type=['mp4', 'avi', 'mov', 'mkv'],
#             help="Upload a video file for license plate detection"
#         )
        
#         st.markdown("---")
        
#         # Processing options
#         st.subheader("Processing Options")
#         process_button = st.button("🚀 Start Processing", type="primary", use_container_width=True)
        
#         if uploaded_file and process_button:
#             st.session_state.processing_complete = False
        
#         st.markdown("---")
        
#         # Instructions
#         with st.expander("ℹ️ Instructions"):
#             st.markdown("""
#             1. Upload a video file (MP4, AVI, MOV, MKV)
#             2. Click 'Start Processing'
#             3. Wait for processing to complete
#             4. View results and download outputs
#             """)
        
#         # About
#         with st.expander("📋 About"):
#             st.markdown("""
#             This ALPR system uses:
#             - YOLOv8 for vehicle and license plate detection
#             - SORT algorithm for tracking
#             - PaddleOCR for text recognition
#             - Kenyan license plate format validation
#             """)
    
#     # Main content area
#     col1, col2 = st.columns([1, 1])
    
#     with col1:
#         st.subheader("📤 Input Video")
#         if uploaded_file is not None:
#             # Save uploaded file temporarily
#             with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp_file:
#                 tmp_file.write(uploaded_file.read())
#                 video_path = tmp_file.name
            
#             # Display video
#             st.video(video_path)
            
#             # Video info
#             cap = cv2.VideoCapture(video_path)
#             fps = int(cap.get(cv2.CAP_PROP_FPS))
#             frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
#             duration = frame_count / fps
#             cap.release()
            
#             # Stats cards
#             col_info1, col_info2, col_info3 = st.columns(3)
#             with col_info1:
#                 st.metric("Duration", f"{duration:.1f}s")
#             with col_info2:
#                 st.metric("FPS", fps)
#             with col_info3:
#                 st.metric("Frames", frame_count)
#         else:
#             st.info("👈 Please upload a video file from the sidebar")
    
#     with col2:
#         st.subheader("📊 Processing & Results")
        
#         if uploaded_file and process_button:
#             with st.spinner("Processing video..."):
#                 # Progress tracking
#                 progress_bar = st.progress(0)
#                 status_text = st.empty()
                
#                 # Process video
#                 try:
#                     output_video_path, csv_path, results = process_video(
#                         video_path, progress_bar, status_text
#                     )
                    
#                     # Store in session state
#                     st.session_state.processing_complete = True
#                     st.session_state.output_video = output_video_path
#                     st.session_state.results_df = pd.read_csv(csv_path)
                    
#                     # Success message
#                     st.markdown('<div class="success-box">✅ Processing completed successfully!</div>', 
#                               unsafe_allow_html=True)
                    
#                 except Exception as e:
#                     st.error(f"Error processing video: {str(e)}")
        
#         # Display results if processing is complete
#         if st.session_state.processing_complete and st.session_state.results_df is not None:
#             df = st.session_state.results_df
            
#             # Summary stats
#             col_stat1, col_stat2, col_stat3 = st.columns(3)
#             with col_stat1:
#                 st.metric("Unique Plates", len(df['license_number'].unique()))
#             with col_stat2:
#                 st.metric("Frames Processed", df['frame_nmr'].max() + 1)
#             with col_stat3:
#                 st.metric("Detections", len(df))
            
#             # Display detected plates
#             st.subheader("📝 Detected License Plates")
            
#             # Group by car_id to show unique plates
#             unique_plates = df.groupby('car_id').agg({
#                 'license_number': 'first',
#                 'license_number_score': 'max',
#                 'frame_nmr': 'count'
#             }).reset_index()
            
#             unique_plates.columns = ['Car ID', 'License Plate', 'Confidence Score', 'Detections']
            
#             # Format score as percentage
#             unique_plates['Confidence Score'] = unique_plates['Confidence Score'].apply(
#                 lambda x: f"{x:.1%}"
#             )
            
#             st.dataframe(unique_plates, use_container_width=True)
            
#             # Download buttons
#             st.subheader("💾 Download Results")
#             col_dl1, col_dl2, col_dl3 = st.columns(3)
            
#             with col_dl1:
#                 # Download CSV
#                 csv = st.session_state.results_df.to_csv(index=False)
#                 st.download_button(
#                     label="📥 Download CSV",
#                     data=csv,
#                     file_name="alpr_results.csv",
#                     mime="text/csv",
#                     use_container_width=True
#                 )
            
#             with col_dl2:
#                 # Download processed video
#                 if st.session_state.output_video:
#                     with open(st.session_state.output_video, 'rb') as f:
#                         video_bytes = f.read()
#                     st.download_button(
#                         label="📥 Download Video",
#                         data=video_bytes,
#                         file_name="processed_video.mp4",
#                         mime="video/mp4",
#                         use_container_width=True
#                     )
            
#             with col_dl3:
#                 # Create zip with both files
#                 zip_buffer = io.BytesIO()
#                 with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
#                     zip_file.writestr('results.csv', csv)
#                     if st.session_state.output_video:
#                         with open(st.session_state.output_video, 'rb') as f:
#                             zip_file.writestr('processed_video.mp4', f.read())
                
#                 st.download_button(
#                     label="📦 Download All (ZIP)",
#                     data=zip_buffer.getvalue(),
#                     file_name="alpr_results.zip",
#                     mime="application/zip",
#                     use_container_width=True
#                 )
            
#             # Display sample detections
#             st.subheader("🔍 Sample Detections")
#             sample_frames = df['frame_nmr'].unique()[:3]
            
#             sample_cols = st.columns(3)
#             for idx, frame_nmr in enumerate(sample_frames):
#                 with sample_cols[idx]:
#                     frame_data = df[df['frame_nmr'] == frame_nmr].iloc[0]
#                     st.write(f"**Frame {frame_nmr}**")
#                     st.write(f"Plate: {frame_data['license_number']}")
#                     st.write(f"Confidence: {frame_data['license_number_score']:.1%}")
    
#     # Footer
#     st.markdown("---")
#     st.markdown(
#         "<div style='text-align: center; color: gray; padding: 10px;'>"
#         "Built with Streamlit • YOLOv8 • PaddleOCR"
#         "</div>",
#         unsafe_allow_html=True
#     )

# if __name__ == "__main__":
#     main()


#! CODE PROJECT 2 


# import streamlit as st
# import cv2
# import numpy as np
# import tempfile
# import os
# from pathlib import Path
# import time
# import pandas as pd
# from PIL import Image
# import io as python_io
# import zipfile
# from datetime import datetime

# # Your existing imports
# from ultralytics import YOLO
# from sort.sort import *
# from util import get_car, read_license_plate, write_csv

# # Page configuration
# st.set_page_config(
#     page_title="Automatic License Plate Recognition",
#     page_icon="🚗",
#     layout="wide"
# )

# # Custom CSS
# st.markdown("""
#     <style>
#     .stApp {
#         background-color: #f5f5f5;
        
#     }
#     .main-header {
#         background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
#         padding: 20px;
#         border-radius: 10px;
#         color: white;
#         text-align: center;
#         margin-bottom: 30px;
#     }
#     .success-box {
#         background-color: #d4edda;
#         color: #155724;
#         padding: 15px;
#         border-radius: 5px;
#         margin: 10px 0;
#     }
#     .camera-container {
#         border: 3px solid #667eea;
#         border-radius: 10px;
#         padding: 10px;
#         background-color: white;
#     }
#     </style>
# """, unsafe_allow_html=True)

# # Initialize session state
# if 'processing_complete' not in st.session_state:
#     st.session_state.processing_complete = False
# if 'results_df' not in st.session_state:
#     st.session_state.results_df = None
# if 'output_video' not in st.session_state:
#     st.session_state.output_video = None
# if 'camera_active' not in st.session_state:
#     st.session_state.camera_active = False
# if 'detected_plates_history' not in st.session_state:
#     st.session_state.detected_plates_history = set()
# if 'captured_images' not in st.session_state:
#     st.session_state.captured_images = []

# @st.cache_resource
# def load_models():
#     """Load YOLO models (cached)"""
#     vehicles = [2, 3, 5, 7]  # car, motorcycle, bus, truck
#     coco_model = YOLO("yolov8n.pt")
#     license_detector = YOLO("runs/detect/train/weights/best.pt")
#     return coco_model, license_detector, vehicles

# def process_video(video_path, progress_bar, status_text, conf_threshold=0.5):
#     """Process video with ALPR"""
    
#     # Load models
#     coco_model, license_detector, vehicles = load_models()
    
#     # Initialize tracker
#     motion_tracker = Sort()
    
#     # Results dictionary
#     results = {}
    
#     # Load video
#     cap = cv2.VideoCapture(video_path)
    
#     # Get video properties for output
#     fps = int(cap.get(cv2.CAP_PROP_FPS))
#     width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
#     height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
#     total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    
#     # Create output video writer
#     temp_output = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
#     output_path = temp_output.name
#     fourcc = cv2.VideoWriter_fourcc(*'mp4v')
#     out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
#     frame_nmr = -1
#     ret = True
    
#     detected_plates = set()
    
#     while ret:
#         frame_nmr += 1
#         ret, frame = cap.read()
        
#         # Update progress
#         if total_frames > 0:
#             progress = (frame_nmr + 1) / total_frames
#             progress_bar.progress(progress)
#             status_text.text(f"Processing frame {frame_nmr + 1}/{total_frames}")
        
#         if ret and frame is not None:
#             results[frame_nmr] = {}
            
#             # Detect vehicles
#             detections = coco_model(frame)[0]
#             vehicles_detected = []
            
#             for detection in detections.boxes.data.tolist():
#                 x1, y1, x2, y2, score, class_id = detection
#                 if int(class_id) in vehicles and score > conf_threshold:
#                     vehicles_detected.append([x1, y1, x2, y2, score])
            
#             # Track vehicles
#             if len(vehicles_detected) > 0:
#                 tracked_ids = motion_tracker.update(np.array(vehicles_detected))
#             else:
#                 tracked_ids = np.empty((0, 5))
            
#             # Detect license plates
#             license_plates = license_detector(frame)[0]
            
#             for lp in license_plates.boxes.data.tolist():
#                 lx1, ly1, lx2, ly2, lscore, lclass_id = lp
                
#                 if lscore < conf_threshold:
#                     continue
                
#                 # Assign license plate to vehicle
#                 xcar1, ycar1, xcar2, ycar2, car_id = get_car(lp, tracked_ids)
                
#                 if car_id != -1:
#                     # Crop license plate
#                     license_plate_crop = frame[int(ly1):int(ly2), int(lx1):int(lx2)]
                    
#                     if license_plate_crop.size == 0:
#                         continue
                    
#                     # Preprocess plate
#                     license_plate_crop_gray = cv2.cvtColor(license_plate_crop, cv2.COLOR_BGR2GRAY)
#                     _, license_plate_crop_thresh = cv2.threshold(license_plate_crop_gray, 64, 255, cv2.THRESH_BINARY_INV)
#                     license_plate_crop_color = cv2.cvtColor(license_plate_crop_thresh, cv2.COLOR_GRAY2BGR)
                    
#                     # Read plate text
#                     license_plate_text, license_plate_score = read_license_plate(license_plate_crop_color)
                    
#                     if license_plate_text is not None and license_plate_score > 0.3:
#                         detected_plates.add(license_plate_text)
                        
#                         results[frame_nmr][car_id] = {
#                             'car': {'bbox': [xcar1, ycar1, xcar2, ycar2]},
#                             'license_plate': {
#                                 'bbox': [lx1, ly1, lx2, ly2],
#                                 'text': license_plate_text,
#                                 'text_score': license_plate_score,
#                                 'bbox_score': lscore
#                             }
#                         }
                        
#                         # Draw on frame
#                         cv2.rectangle(frame, (int(xcar1), int(ycar1)), (int(xcar2), int(ycar2)), (0, 255, 0), 2)
#                         cv2.rectangle(frame, (int(lx1), int(ly1)), (int(lx2), int(ly2)), (0, 0, 255), 2)
#                         cv2.putText(frame, license_plate_text, (int(lx1), int(ly1)-10),
#                                   cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
            
#             out.write(frame)
    
#     cap.release()
#     out.release()
    
#     # Write CSV results
#     csv_path = tempfile.NamedTemporaryFile(delete=False, suffix='.csv').name
#     write_csv(results, csv_path)
    
#     return output_path, csv_path, results, detected_plates

# def process_single_image(image, coco_model, license_detector, vehicles, conf_threshold=0.5):
#     """Process a single image for license plate detection"""
    
#     # Convert PIL Image to numpy array if needed
#     if isinstance(image, Image.Image):
#         frame = np.array(image)
#         frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
#     else:
#         frame = image
    
#     # Initialize tracker (though not really needed for single image)
#     motion_tracker = Sort()
    
#     # Detect vehicles
#     detections = coco_model(frame)[0]
#     vehicles_detected = []
    
#     for detection in detections.boxes.data.tolist():
#         x1, y1, x2, y2, score, class_id = detection
#         if int(class_id) in vehicles and score > conf_threshold:
#             vehicles_detected.append([x1, y1, x2, y2, score])
    
#     # Track vehicles (simplified for single image)
#     if len(vehicles_detected) > 0:
#         tracked_ids = motion_tracker.update(np.array(vehicles_detected))
#     else:
#         tracked_ids = np.empty((0, 5))
    
#     # Detect license plates
#     license_plates = license_detector(frame)[0]
    
#     results = []
    
#     for lp in license_plates.boxes.data.tolist():
#         lx1, ly1, lx2, ly2, lscore, lclass_id = lp
        
#         if lscore < conf_threshold:
#             continue
        
#         # Assign license plate to vehicle
#         xcar1, ycar1, xcar2, ycar2, car_id = get_car(lp, tracked_ids)
        
#         if car_id != -1:
#             # Crop license plate
#             license_plate_crop = frame[int(ly1):int(ly2), int(lx1):int(lx2)]
            
#             if license_plate_crop.size == 0:
#                 continue
            
#             # Preprocess plate
#             license_plate_crop_gray = cv2.cvtColor(license_plate_crop, cv2.COLOR_BGR2GRAY)
#             _, license_plate_crop_thresh = cv2.threshold(license_plate_crop_gray, 64, 255, cv2.THRESH_BINARY_INV)
#             license_plate_crop_color = cv2.cvtColor(license_plate_crop_thresh, cv2.COLOR_GRAY2BGR)
            
#             # Read plate text
#             license_plate_text, license_plate_score = read_license_plate(license_plate_crop_color)
            
#             if license_plate_text is not None and license_plate_score > 0.3:
#                 # Draw on frame
#                 cv2.rectangle(frame, (int(xcar1), int(ycar1)), (int(xcar2), int(ycar2)), (0, 255, 0), 2)
#                 cv2.rectangle(frame, (int(lx1), int(ly1)), (int(lx2), int(ly2)), (0, 0, 255), 2)
#                 cv2.putText(frame, license_plate_text, (int(lx1), int(ly1)-10),
#                           cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                
#                 results.append({
#                     'plate': license_plate_text,
#                     'confidence': license_plate_score,
#                     'bbox': [lx1, ly1, lx2, ly2]
#                 })
    
#     return frame, results

# def main():
#     # Header
#     st.markdown('<div class="main-header">', unsafe_allow_html=True)
#     st.title("🚗 Automatic License Plate Recognition System")
#     st.markdown("Upload video or use camera for real-time license plate detection")
#     st.markdown('</div>', unsafe_allow_html=True)
    
#     # Sidebar
#     with st.sidebar:
#         st.header("⚙️ Settings")
        
#         # Detection settings
#         st.subheader("Detection Settings")
#         conf_threshold = st.slider(
#             "Confidence Threshold",
#             min_value=0.1,
#             max_value=1.0,
#             value=0.5,
#             step=0.05
#         )
        
#         st.markdown("---")
        
#         # Mode selection
#         mode = st.radio(
#             "Select Mode",
#             ["📁 Upload Video", "📸 Take Photo", "🎥 Live Camera"],
#             help="Choose how to capture input"
#         )
        
#         st.markdown("---")
        
#         # About
#         with st.expander("📋 About"):
#             st.markdown("""
#             This ALPR system uses:
#             - YOLOv8 for detection
#             - SORT for tracking
#             - PaddleOCR for text recognition
#             - Kenyan license plate format
#             """)
    
#     # Main content based on mode
#     if mode == "📁 Upload Video":
#         video_mode(conf_threshold)
#     elif mode == "📸 Take Photo":
#         photo_mode(conf_threshold)
#     elif mode == "🎥 Live Camera":
#         live_camera_mode(conf_threshold)

# def video_mode(conf_threshold):
#     """Handle video upload mode"""
#     col1, col2 = st.columns([1, 1])
    
#     with col1:
#         st.subheader("📤 Input Video")
#         uploaded_file = st.file_uploader(
#             "Upload Video",
#             type=['mp4', 'avi', 'mov', 'mkv']
#         )
        
#         if uploaded_file is not None:
#             # Save uploaded file temporarily
#             with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp_file:
#                 tmp_file.write(uploaded_file.read())
#                 video_path = tmp_file.name
            
#             # Display video
#             st.video(video_path)
            
#             # Process button
#             if st.button("🚀 Start Processing", type="primary", use_container_width=True):
#                 with st.spinner("Processing video..."):
#                     progress_bar = st.progress(0)
#                     status_text = st.empty()
                    
#                     try:
#                         output_video_path, csv_path, results, detected_plates = process_video(
#                             video_path, progress_bar, status_text, conf_threshold
#                         )
                        
#                         st.session_state.processing_complete = True
#                         st.session_state.output_video = output_video_path
#                         st.session_state.results_df = pd.read_csv(csv_path)
#                         st.session_state.detected_plates = detected_plates
                        
#                         st.markdown('<div class="success-box">✅ Processing completed successfully!</div>', 
#                                   unsafe_allow_html=True)
                        
#                     except Exception as e:
#                         st.error(f"Error processing video: {str(e)}")
    
#     with col2:
#         display_results()

# def photo_mode(conf_threshold):
#     """Handle photo capture mode using Streamlit's camera_input"""
#     st.subheader("📸 Take a Photo")
    
#     # Camera input
#     img_file_buffer = st.camera_input("Take a picture", key="camera")
    
#     if img_file_buffer is not None:
#         # Load models
#         with st.spinner("Loading models..."):
#             coco_model, license_detector, vehicles = load_models()
        
#         # Read image
#         bytes_data = img_file_buffer.getvalue()
#         cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)
        
#         # Process image
#         with st.spinner("Detecting license plates..."):
#             processed_frame, results = process_single_image(cv2_img, coco_model, license_detector, vehicles, conf_threshold)
        
#         # Display results
#         col1, col2 = st.columns(2)
        
#         with col1:
#             st.subheader("Original Image")
#             st.image(img_file_buffer)
        
#         with col2:
#             st.subheader("Processed Image")
#             processed_frame_rgb = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
#             st.image(processed_frame_rgb)
        
#         # Show detection results
#         if results:
#             st.subheader("📝 Detected License Plates")
#             results_df = pd.DataFrame(results)
#             st.dataframe(results_df, use_container_width=True)
            
#             # Add to history
#             for result in results:
#                 st.session_state.detected_plates_history.add(result['plate'])
#         else:
#             st.info("No license plates detected in the image")

# def live_camera_mode(conf_threshold):
#     """Handle live camera mode using Streamlit's native camera"""
#     st.subheader("🎥 Live Camera Detection")
    
#     # Load models
#     with st.spinner("Loading models..."):
#         coco_model, license_detector, vehicles = load_models()
    
#     # Create placeholders
#     camera_placeholder = st.empty()
#     results_placeholder = st.empty()
#     history_placeholder = st.empty()
    
#     # Control buttons
#     col1, col2, col3 = st.columns(3)
    
#     with col1:
#         if st.button("▶️ Start Detection", type="primary", use_container_width=True):
#             st.session_state.camera_active = True
    
#     with col2:
#         if st.button("⏹️ Stop Detection", use_container_width=True):
#             st.session_state.camera_active = False
    
#     with col3:
#         if st.button("🗑️ Clear History", use_container_width=True):
#             st.session_state.detected_plates_history.clear()
    
#     # Camera feed
#     if st.session_state.camera_active:
#         # Use Streamlit's camera input in a loop
#         img_file_buffer = st.camera_input("Take a photo", key="live_camera", disabled=not st.session_state.camera_active)
        
#         if img_file_buffer is not None:
#             # Read image
#             bytes_data = img_file_buffer.getvalue()
#             cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)
            
#             # Process image
#             processed_frame, results = process_single_image(cv2_img, coco_model, license_detector, vehicles, conf_threshold)
            
#             # Display processed image
#             processed_frame_rgb = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
#             camera_placeholder.image(processed_frame_rgb)
            
#             # Update results
#             if results:
#                 for result in results:
#                     st.session_state.detected_plates_history.add(result['plate'])
                
#                 # Show current detection
#                 results_df = pd.DataFrame(results)
#                 results_placeholder.dataframe(results_df[['plate', 'confidence']], use_container_width=True)
            
#             # Show detection history
#             if st.session_state.detected_plates_history:
#                 history_df = pd.DataFrame({
#                     'Detected Plates': list(st.session_state.detected_plates_history)
#                 })
#                 history_placeholder.subheader("📊 Detection History")
#                 history_placeholder.dataframe(history_df, use_container_width=True)
            
#             # Add a small delay to control capture rate
#             time.sleep(1)
            
#             # Rerun to capture next frame
#             st.rerun()

# def display_results():
#     """Display processing results"""
#     if st.session_state.processing_complete and st.session_state.results_df is not None:
#         df = st.session_state.results_df
        
#         st.subheader("📊 Processing Results")
        
#         # Summary stats
#         col_stat1, col_stat2, col_stat3 = st.columns(3)
#         with col_stat1:
#             unique_plates = len(df['license_number'].unique()) if 'license_number' in df.columns else 0
#             st.metric("Unique Plates", unique_plates)
#         with col_stat2:
#             st.metric("Total Detections", len(df))
#         with col_stat3:
#             if hasattr(st.session_state, 'detected_plates'):
#                 st.metric("Unique Detections", len(st.session_state.detected_plates))
        
#         # Display detected plates
#         if 'license_number' in df.columns:
#             unique_plates_df = df.groupby('car_id').agg({
#                 'license_number': 'first',
#                 'license_number_score': 'max',
#                 'frame_nmr': 'count'
#             }).reset_index()
            
#             unique_plates_df.columns = ['Car ID', 'License Plate', 'Confidence Score', 'Detections']
#             unique_plates_df['Confidence Score'] = unique_plates_df['Confidence Score'].apply(
#                 lambda x: f"{x:.1%}"
#             )
            
#             st.dataframe(unique_plates_df, use_container_width=True)
        
#         # Download buttons
#         st.subheader("💾 Download Results")
#         col_dl1, col_dl2, col_dl3 = st.columns(3)
        
#         with col_dl1:
#             csv = st.session_state.results_df.to_csv(index=False)
#             st.download_button(
#                 label="📥 Download CSV",
#                 data=csv,
#                 file_name="alpr_results.csv",
#                 mime="text/csv",
#                 use_container_width=True
#             )
        
#         with col_dl2:
#             if st.session_state.output_video:
#                 with open(st.session_state.output_video, 'rb') as f:
#                     video_bytes = f.read()
#                 st.download_button(
#                     label="📥 Download Video",
#                     data=video_bytes,
#                     file_name="processed_video.mp4",
#                     mime="video/mp4",
#                     use_container_width=True
#                 )
        
#         with col_dl3:
#             zip_buffer = python_io.BytesIO()
#             with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
#                 zip_file.writestr('results.csv', csv)
#                 if st.session_state.output_video:
#                     with open(st.session_state.output_video, 'rb') as f:
#                         zip_file.writestr('processed_video.mp4', f.read())
            
#             st.download_button(
#                 label="📦 Download All (ZIP)",
#                 data=zip_buffer.getvalue(),
#                 file_name="alpr_results.zip",
#                 mime="application/zip",
#                 use_container_width=True
#             )

# if __name__ == "__main__":
#     main()

# CODE 3

import streamlit as st
import cv2
import numpy as np
import tempfile
import os
from pathlib import Path
import time
import pandas as pd
from PIL import Image
import io as python_io
import zipfile
from datetime import datetime
import traceback

# Your existing imports
from ultralytics import YOLO
from sort.sort import *
from util import get_car, read_license_plate, write_csv

# Page configuration
st.set_page_config(
    page_title="Automatic License Plate Recognition",
    page_icon="🚗",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS with proper text colors for both light and dark backgrounds
st.markdown("""
    <style>
    /* Main background and text colors */
    .stApp {
        background-color: #f5f5f5;
    }
    
    /* Main content text - BLACK on light background */
    .stMarkdown, .stText, p, li, h1, h2, h3, h4, h5, h6 {
        color: #000000 !important;
    }
    
    /* SIDEBAR SPECIFIC STYLES - WHITE text on dark background */
    section[data-testid="stSidebar"] {
        background-color: #1e1e2f !important;
    }
    
    section[data-testid="stSidebar"] .stMarkdown,
    section[data-testid="stSidebar"] .stText,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] li,
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] h4,
    section[data-testid="stSidebar"] h5,
    section[data-testid="stSidebar"] h6 {
        color: #ffffff !important;
    }
    
    /* Sidebar labels and text elements */
    section[data-testid="stSidebar"] .stSlider label,
    section[data-testid="stSidebar"] .stRadio label,
    section[data-testid="stSidebar"] .stSelectbox label,
    section[data-testid="stSidebar"] .stMultiselect label,
    section[data-testid="stSidebar"] .stNumberInput label {
        color: #ffffff !important;
    }
    
    /* Sidebar expander */
    section[data-testid="stSidebar"] .streamlit-expanderHeader {
        color: #ffffff !important;
        background-color: #2d2d44 !important;
    }
    
    /* Sidebar slider numbers */
    section[data-testid="stSidebar"] .stSlider div[data-baseweb="slider"] div {
        color: #ffffff !important;
    }
    
    /* Sidebar radio buttons - the text */
    section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label {
        color: #ffffff !important;
    }
    
    /* Sidebar radio button - selected state */
    section[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label[data-checked="true"] {
        color: #ffffff !important;
        font-weight: bold;
    }
    
    /* Sidebar select box */
    section[data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] span {
        color: #ffffff !important;
    }
    
    /* Sidebar info boxes */
    section[data-testid="stSidebar"] .stAlert {
        background-color: #2d2d44 !important;
        color: #ffffff !important;
    }
    
    /* Sidebar success/warning/info messages */
    section[data-testid="stSidebar"] .stSuccess,
    section[data-testid="stSidebar"] .stWarning,
    section[data-testid="stSidebar"] .stInfo,
    section[data-testid="stSidebar"] .stError {
        color: #ffffff !important;
    }
    
    /* Sidebar metric labels */
    section[data-testid="stSidebar"] [data-testid="stMetricLabel"] {
        color: #cccccc !important;
    }
    
    section[data-testid="stSidebar"] [data-testid="stMetricValue"] {
        color: #ffffff !important;
    }
    
    /* Sidebar divider */
    section[data-testid="stSidebar"] hr {
        border-color: #444466 !important;
    }
    
    /* Progress bar styling */
    .stProgress > div > div > div > div {
        background-color: #667eea !important;
    }
    
    /* Header styling with white text */
    .main-header {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        margin-bottom: 30px;
    }
    
    .main-header h1, .main-header p {
        color: #ffffff !important;
    }
    
    /* Success box */
    .success-box {
        background-color: #d4edda;
        color: #155724 !important;
        padding: 15px;
        border-radius: 5px;
        margin: 10px 0;
        border: 1px solid #c3e6cb;
    }
    
    /* Info box */
    .info-box {
        background-color: #cce5ff;
        color: #004085 !important;
        padding: 15px;
        border-radius: 5px;
        margin: 10px 0;
        border: 1px solid #b8daff;
    }
    
    /* Warning box */
    .warning-box {
        background-color: #fff3cd;
        color: #856404 !important;
        padding: 15px;
        border-radius: 5px;
        margin: 10px 0;
        border: 1px solid #ffeeba;
    }
    
    /* Stats cards */
    .stats-card {
        background-color: white;
        padding: 20px;
        border-radius: 10px;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        margin: 10px 0;
        color: #000000 !important;
    }
    
    /* Metric labels */
    .metric-label {
        color: #666666 !important;
        font-size: 0.9em;
    }
    
    .metric-value {
        color: #000000 !important;
        font-size: 1.8em;
        font-weight: bold;
    }
    
    /* Dataframe styling */
    .dataframe {
        color: #000000 !important;
    }
    
    .dataframe th {
        background-color: #f0f0f0 !important;
        color: #000000 !important;
        font-weight: bold;
    }
    
    .dataframe td {
        color: #000000 !important;
    }
    
    /* Button text */
    .stButton button {
        color: #ffffff !important;
        font-weight: bold;
    }
    
    /* File uploader text */
    .stFileUploader label {
        color: #000000 !important;
    }
    
    /* Camera input text */
    .stCameraInput label {
        color: #000000 !important;
    }
    
    /* Camera container */
    .camera-container {
        border: 3px solid #667eea;
        border-radius: 10px;
        padding: 10px;
        background-color: white;
    }
    
    /* Detection results box */
    .detection-box {
        background-color: white;
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #667eea;
        margin: 10px 0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.1);
    }
    
    .detection-box p {
        color: #000000 !important;
        margin: 5px 0;
    }
    
    .plate-number {
        font-family: monospace;
        font-size: 1.2em;
        font-weight: bold;
        color: #667eea !important;
    }
    
    /* Progress info box */
    .progress-info {
        background-color: #f8f9fa;
        padding: 15px;
        border-radius: 8px;
        margin: 10px 0;
        border: 1px solid #dee2e6;
    }
    
    /* Footer */
    .footer {
        text-align: center;
        color: #666666 !important;
        padding: 20px;
        font-size: 0.9em;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    
    .stTabs [data-baseweb="tab"] {
        color: #000000 !important;
        background-color: #f0f0f0;
        border-radius: 4px;
        padding: 8px 16px;
    }
    
    .stTabs [aria-selected="true"] {
        background-color: #667eea !important;
        color: #ffffff !important;
    }
    
    /* Code blocks */
    code {
        color: #e83e8c !important;
        background-color: #f8f9fa;
    }
    
    /* Links */
    a {
        color: #667eea !important;
    }
    
    a:hover {
        color: #764ba2 !important;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'processing_complete' not in st.session_state:
    st.session_state.processing_complete = False
if 'results_df' not in st.session_state:
    st.session_state.results_df = None
if 'output_video' not in st.session_state:
    st.session_state.output_video = None
if 'camera_active' not in st.session_state:
    st.session_state.camera_active = False
if 'detected_plates_history' not in st.session_state:
    st.session_state.detected_plates_history = set()
if 'captured_images' not in st.session_state:
    st.session_state.captured_images = []
if 'processing_stats' not in st.session_state:
    st.session_state.processing_stats = {}

@st.cache_resource
def load_models():
    """Load YOLO models (cached)"""
    vehicles = [2, 3, 5, 7]  # car, motorcycle, bus, truck
    coco_model = YOLO("yolov8n.pt")
    license_detector = YOLO("runs/detect/train/weights/best.pt")
    return coco_model, license_detector, vehicles

def format_time(seconds):
    """Format seconds into HH:MM:SS or MM:SS"""
    if seconds < 0:
        return "Calculating..."
    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    seconds = int(seconds % 60)
    
    if hours > 0:
        return f"{hours}h {minutes}m {seconds}s"
    elif minutes > 0:
        return f"{minutes}m {seconds}s"
    else:
        return f"{seconds}s"

def process_video(video_path, progress_bar, status_text, time_text, fps_text, eta_text, conf_threshold=0.5):
    """Process video with ALPR and show detailed progress"""
    
    # Load models
    coco_model, license_detector, vehicles = load_models()
    
    # Initialize tracker
    motion_tracker = Sort()
    
    # Results dictionary
    results = {}
    
    # Load video
    cap = cv2.VideoCapture(video_path)
    
    # Get video properties for output
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    video_duration = total_frames / fps if fps > 0 else 0
    
    # Create output video writer
    temp_output = tempfile.NamedTemporaryFile(delete=False, suffix='.mp4')
    output_path = temp_output.name
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
    
    frame_nmr = 0
    ret = True
    
    detected_plates = set()
    
    # Initialize progress tracking
    start_time = time.time()
    last_update_time = start_time
    frames_processed = 0
    
    # Initialize progress display
    progress_bar.progress(0.0)
    status_text.text("Initializing video processing...")
    time_text.text("Elapsed: 0s")
    fps_text.text("Speed: -- fps")
    eta_text.text("ETA: --")
    
    # Store stats for final report
    stats = {
        'start_time': start_time,
        'total_frames': total_frames,
        'fps_target': fps,
        'frames_processed': 0,
        'plates_detected': 0
    }
    
    while ret:
        ret, frame = cap.read()
        
        if ret and frame is not None:
            frame_nmr += 1
            frames_processed += 1
            
            # Calculate progress (ensure between 0 and 1)
            progress_value = min(frame_nmr / total_frames, 1.0) if total_frames > 0 else 0
            progress_bar.progress(progress_value)
            
            # Calculate performance metrics every 10 frames or at the end
            current_time = time.time()
            if frame_nmr % 10 == 0 or frame_nmr == total_frames:
                elapsed = current_time - start_time
                frames_per_sec = frame_nmr / elapsed if elapsed > 0 else 0
                
                # Calculate ETA
                if frames_per_sec > 0:
                    remaining_frames = total_frames - frame_nmr
                    eta_seconds = remaining_frames / frames_per_sec
                    eta_str = format_time(eta_seconds)
                else:
                    eta_str = "Calculating..."
                
                # Calculate percentage
                percentage = progress_value * 100
                
                # Update displays
                status_text.text(f"Processing: Frame {frame_nmr}/{total_frames} ({percentage:.1f}%)")
                time_text.text(f"Elapsed: {format_time(elapsed)}")
                fps_text.text(f"Speed: {frames_per_sec:.1f} fps")
                eta_text.text(f"ETA: {eta_str}")
                
                last_update_time = current_time
            
            results[frame_nmr] = {}
            
            # Detect vehicles
            detections = coco_model(frame)[0]
            vehicles_detected = []
            
            for detection in detections.boxes.data.tolist():
                x1, y1, x2, y2, score, class_id = detection
                if int(class_id) in vehicles and score > conf_threshold:
                    vehicles_detected.append([x1, y1, x2, y2, score])
            
            # Track vehicles
            if len(vehicles_detected) > 0:
                tracked_ids = motion_tracker.update(np.array(vehicles_detected))
            else:
                tracked_ids = np.empty((0, 5))
            
            # Detect license plates
            license_plates = license_detector(frame)[0]
            
            for lp in license_plates.boxes.data.tolist():
                lx1, ly1, lx2, ly2, lscore, lclass_id = lp
                
                if lscore < conf_threshold:
                    continue
                
                # Assign license plate to vehicle
                xcar1, ycar1, xcar2, ycar2, car_id = get_car(lp, tracked_ids)
                
                if car_id != -1:
                    # Crop license plate
                    license_plate_crop = frame[int(ly1):int(ly2), int(lx1):int(lx2)]
                    
                    if license_plate_crop.size == 0:
                        continue
                    
                    # Preprocess plate
                    license_plate_crop_gray = cv2.cvtColor(license_plate_crop, cv2.COLOR_BGR2GRAY)
                    _, license_plate_crop_thresh = cv2.threshold(license_plate_crop_gray, 64, 255, cv2.THRESH_BINARY_INV)
                    license_plate_crop_color = cv2.cvtColor(license_plate_crop_thresh, cv2.COLOR_GRAY2BGR)
                    
                    # Read plate text
                    license_plate_text, license_plate_score = read_license_plate(license_plate_crop_color)
                    
                    if license_plate_text is not None and license_plate_score > 0.3:
                        detected_plates.add(license_plate_text)
                        stats['plates_detected'] += 1
                        
                        results[frame_nmr][car_id] = {
                            'car': {'bbox': [xcar1, ycar1, xcar2, ycar2]},
                            'license_plate': {
                                'bbox': [lx1, ly1, lx2, ly2],
                                'text': license_plate_text,
                                'text_score': license_plate_score,
                                'bbox_score': lscore
                            }
                        }
                        
                        # Draw on frame
                        cv2.rectangle(frame, (int(xcar1), int(ycar1)), (int(xcar2), int(ycar2)), (0, 255, 0), 2)
                        cv2.rectangle(frame, (int(lx1), int(ly1)), (int(lx2), int(ly2)), (0, 0, 255), 2)
                        cv2.putText(frame, license_plate_text, (int(lx1), int(ly1)-10),
                                  cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
            
            out.write(frame)
    
    # Final update
    total_time = time.time() - start_time
    avg_fps = frame_nmr / total_time if total_time > 0 else 0
    
    progress_bar.progress(1.0)
    status_text.text(f"✅ Completed! Processed {frame_nmr} frames in {format_time(total_time)}")
    time_text.text(f"Total time: {format_time(total_time)}")
    fps_text.text(f"Average speed: {avg_fps:.1f} fps")
    eta_text.text(f"Plates detected: {len(detected_plates)}")
    
    # Store stats
    stats['total_time'] = total_time
    stats['avg_fps'] = avg_fps
    stats['unique_plates'] = len(detected_plates)
    stats['frames_processed'] = frame_nmr
    st.session_state.processing_stats = stats
    
    cap.release()
    out.release()
    
    # Write CSV results
    csv_path = tempfile.NamedTemporaryFile(delete=False, suffix='.csv').name
    write_csv(results, csv_path)
    
    return output_path, csv_path, results, detected_plates

def process_single_image(image, coco_model, license_detector, vehicles, conf_threshold=0.5):
    """Process a single image for license plate detection"""
    
    # Convert PIL Image to numpy array if needed
    if isinstance(image, Image.Image):
        frame = np.array(image)
        frame = cv2.cvtColor(frame, cv2.COLOR_RGB2BGR)
    else:
        frame = image
    
    # Initialize tracker (though not really needed for single image)
    motion_tracker = Sort()
    
    # Detect vehicles
    detections = coco_model(frame)[0]
    vehicles_detected = []
    
    for detection in detections.boxes.data.tolist():
        x1, y1, x2, y2, score, class_id = detection
        if int(class_id) in vehicles and score > conf_threshold:
            vehicles_detected.append([x1, y1, x2, y2, score])
    
    # Track vehicles (simplified for single image)
    if len(vehicles_detected) > 0:
        tracked_ids = motion_tracker.update(np.array(vehicles_detected))
    else:
        tracked_ids = np.empty((0, 5))
    
    # Detect license plates
    license_plates = license_detector(frame)[0]
    
    results = []
    
    for lp in license_plates.boxes.data.tolist():
        lx1, ly1, lx2, ly2, lscore, lclass_id = lp
        
        if lscore < conf_threshold:
            continue
        
        # Assign license plate to vehicle
        xcar1, ycar1, xcar2, ycar2, car_id = get_car(lp, tracked_ids)
        
        if car_id != -1:
            # Crop license plate
            license_plate_crop = frame[int(ly1):int(ly2), int(lx1):int(lx2)]
            
            if license_plate_crop.size == 0:
                continue
            
            # Preprocess plate
            license_plate_crop_gray = cv2.cvtColor(license_plate_crop, cv2.COLOR_BGR2GRAY)
            _, license_plate_crop_thresh = cv2.threshold(license_plate_crop_gray, 64, 255, cv2.THRESH_BINARY_INV)
            license_plate_crop_color = cv2.cvtColor(license_plate_crop_thresh, cv2.COLOR_GRAY2BGR)
            
            # Read plate text
            license_plate_text, license_plate_score = read_license_plate(license_plate_crop_color)
            
            if license_plate_text is not None and license_plate_score > 0.3:
                # Draw on frame
                cv2.rectangle(frame, (int(xcar1), int(ycar1)), (int(xcar2), int(ycar2)), (0, 255, 0), 2)
                cv2.rectangle(frame, (int(lx1), int(ly1)), (int(lx2), int(ly2)), (0, 0, 255), 2)
                cv2.putText(frame, license_plate_text, (int(lx1), int(ly1)-10),
                          cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                
                results.append({
                    'plate': license_plate_text,
                    'confidence': license_plate_score,
                    'bbox': [lx1, ly1, lx2, ly2]
                })
    
    return frame, results

def main():
    # Header with white text
    st.markdown('<div class="main-header">', unsafe_allow_html=True)
    st.markdown("<h1 style='color: white;'>🚗 Automatic License Plate Recognition System</h1>", unsafe_allow_html=True)
    st.markdown("<p style='color: white;'>Upload video or use camera for real-time license plate detection</p>", unsafe_allow_html=True)
    st.markdown('</div>', unsafe_allow_html=True)
    
    # Sidebar - all text will be white automatically from our CSS
    with st.sidebar:
        st.markdown("## ⚙️ Settings")
        
        # Detection settings
        st.markdown("### Detection Settings")
        conf_threshold = st.slider(
            "Confidence Threshold",
            min_value=0.1,
            max_value=1.0,
            value=0.5,
            step=0.05,
            help="Minimum confidence for detections (higher = fewer false positives)"
        )
        
        st.markdown("---")
        
        # Mode selection
        st.markdown("### Select Mode")
        mode = st.radio(
            "Choose input method",
            ["📁 Upload Video", "📸 Take Photo", "🎥 Live Camera"],
            help="Choose how to capture input",
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        
        # Session stats (if available)
        if st.session_state.processing_stats:
            st.markdown("### 📊 Last Session Stats")
            stats = st.session_state.processing_stats
            st.metric("Frames Processed", stats.get('frames_processed', 0))
            st.metric("Unique Plates", stats.get('unique_plates', 0))
            st.metric("Avg Speed", f"{stats.get('avg_fps', 0):.1f} fps")
            st.metric("Total Time", format_time(stats.get('total_time', 0)))
        
        st.markdown("---")
        
        # About section
        with st.expander("📋 About This Project"):
            st.markdown("""
            **Automatic License Plate Recognition System**
            
            **Technologies Used:**
            - YOLOv8 for vehicle detection
            - Custom YOLO for plate detection
            - SORT algorithm for tracking
            - PaddleOCR for text recognition
            
            **Features:**
            - Kenyan license plate format support
            - Real-time detection
            - Video processing with progress tracking
            - CSV export
            - Performance metrics (FPS, ETA)
            
            """)
    
    # Main content based on mode
    if mode == "📁 Upload Video":
        video_mode(conf_threshold)
    elif mode == "📸 Take Photo":
        photo_mode(conf_threshold)
    elif mode == "🎥 Live Camera":
        live_camera_mode(conf_threshold)

def video_mode(conf_threshold):
    """Handle video upload mode with progress tracking"""
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.markdown("<h3 style='color: #333;'>📤 Input Video</h3>", unsafe_allow_html=True)
        uploaded_file = st.file_uploader(
            "Upload Video",
            type=['mp4', 'avi', 'mov', 'mkv'],
            help="Select a video file to process"
        )
        
        if uploaded_file is not None:
            # Save uploaded file temporarily
            with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded_file.name).suffix) as tmp_file:
                tmp_file.write(uploaded_file.read())
                video_path = tmp_file.name
            
            # Display video
            st.video(video_path)
            
            # Video info
            cap = cv2.VideoCapture(video_path)
            fps = int(cap.get(cv2.CAP_PROP_FPS))
            frame_count = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            duration = frame_count / fps if fps > 0 else 0
            cap.release()
            
            # Video stats
            col_info1, col_info2, col_info3 = st.columns(3)
            with col_info1:
                st.metric("Duration", f"{duration:.1f}s")
            with col_info2:
                st.metric("FPS", fps)
            with col_info3:
                st.metric("Frames", frame_count)
            
            # Process button
            if st.button("🚀 Start Processing", type="primary", use_container_width=True):
                # Create progress display area
                st.markdown("### 📊 Processing Progress")
                
                # Progress bar
                progress_bar = st.progress(0)
                
                # Create columns for metrics
                metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
                
                with metric_col1:
                    status_text = st.empty()
                    status_text.text("Initializing...")
                
                with metric_col2:
                    time_text = st.empty()
                    time_text.text("Elapsed: 0s")
                
                with metric_col3:
                    fps_text = st.empty()
                    fps_text.text("Speed: -- fps")
                
                with metric_col4:
                    eta_text = st.empty()
                    eta_text.text("ETA: --")
                
                # Process video
                try:
                    output_video_path, csv_path, results, detected_plates = process_video(
                        video_path, progress_bar, status_text, time_text, fps_text, eta_text, conf_threshold
                    )
                    
                    st.session_state.processing_complete = True
                    st.session_state.output_video = output_video_path
                    st.session_state.results_df = pd.read_csv(csv_path)
                    st.session_state.detected_plates = detected_plates
                    
                    st.markdown('<div class="success-box">✅ Processing completed successfully!</div>', 
                              unsafe_allow_html=True)
                    
                except Exception as e:
                    st.error(f"Error processing video: {str(e)}")
                    st.code(traceback.format_exc())
    
    with col2:
        display_results()

def photo_mode(conf_threshold):
    """Handle photo capture mode using Streamlit's camera_input"""
    st.markdown("<h3 style='color: #333;'>📸 Take a Photo</h3>", unsafe_allow_html=True)
    
    # Camera input
    img_file_buffer = st.camera_input("Take a picture", key="camera")
    
    if img_file_buffer is not None:
        # Load models
        with st.spinner("Loading models..."):
            coco_model, license_detector, vehicles = load_models()
        
        # Read image
        bytes_data = img_file_buffer.getvalue()
        cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)
        
        # Process image
        with st.spinner("Detecting license plates..."):
            start_time = time.time()
            processed_frame, results = process_single_image(cv2_img, coco_model, license_detector, vehicles, conf_threshold)
            process_time = time.time() - start_time
        
        # Display results
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("<p style='color: #333; font-weight: bold;'>Original Image</p>", unsafe_allow_html=True)
            st.image(img_file_buffer)
        
        with col2:
            st.markdown("<p style='color: #333; font-weight: bold;'>Processed Image</p>", unsafe_allow_html=True)
            processed_frame_rgb = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
            st.image(processed_frame_rgb)
        
        # Processing time
        st.info(f"Processing time: {process_time:.2f} seconds")
        
        # Show detection results
        if results:
            st.markdown("<h4 style='color: #333;'>📝 Detected License Plates</h4>", unsafe_allow_html=True)
            
            # Create styled detection boxes
            for i, result in enumerate(results):
                st.markdown(f"""
                <div class="detection-box">
                    <p><strong>Detection #{i+1}</strong></p>
                    <p><span class="plate-number">{result['plate']}</span></p>
                    <p>Confidence: {result['confidence']:.1%}</p>
                </div>
                """, unsafe_allow_html=True)
            
            # Add to history
            for result in results:
                st.session_state.detected_plates_history.add(result['plate'])
        else:
            st.markdown('<div class="info-box">ℹ️ No license plates detected in the image</div>', 
                      unsafe_allow_html=True)

def live_camera_mode(conf_threshold):
    """Handle live camera mode using Streamlit's native camera"""
    st.markdown("<h3 style='color: #333;'>🎥 Live Camera Detection</h3>", unsafe_allow_html=True)
    
    # Load models
    with st.spinner("Loading models..."):
        coco_model, license_detector, vehicles = load_models()
    
    # Control buttons
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("▶️ Start Detection", type="primary", use_container_width=True):
            st.session_state.camera_active = True
    
    with col2:
        if st.button("⏹️ Stop Detection", use_container_width=True):
            st.session_state.camera_active = False
    
    with col3:
        if st.button("🗑️ Clear History", use_container_width=True):
            st.session_state.detected_plates_history.clear()
            st.success("History cleared!")
    
    # Camera feed
    if st.session_state.camera_active:
        st.markdown('<div class="camera-container">', unsafe_allow_html=True)
        
        # Use Streamlit's camera input in a loop
        img_file_buffer = st.camera_input("Live feed", key="live_camera")
        
        if img_file_buffer is not None:
            # Read image
            bytes_data = img_file_buffer.getvalue()
            cv2_img = cv2.imdecode(np.frombuffer(bytes_data, np.uint8), cv2.IMREAD_COLOR)
            
            # Process image
            start_time = time.time()
            processed_frame, results = process_single_image(cv2_img, coco_model, license_detector, vehicles, conf_threshold)
            process_time = time.time() - start_time
            
            # Display processed image
            processed_frame_rgb = cv2.cvtColor(processed_frame, cv2.COLOR_BGR2RGB)
            st.image(processed_frame_rgb, caption=f"Processed Frame ({process_time:.2f}s)", use_column_width=True)
            
            # Show current detections
            if results:
                st.markdown("<h4 style='color: #333;'>📝 Current Detections</h4>", unsafe_allow_html=True)
                
                for result in results:
                    st.markdown(f"""
                    <div class="detection-box">
                        <p><span class="plate-number">{result['plate']}</span> (Conf: {result['confidence']:.1%})</p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    st.session_state.detected_plates_history.add(result['plate'])
            else:
                st.markdown('<div class="info-box">ℹ️ No license plates detected</div>', 
                          unsafe_allow_html=True)
            
            # Show detection history
            if st.session_state.detected_plates_history:
                st.markdown("<h4 style='color: #333;'>📊 Detection History</h4>", unsafe_allow_html=True)
                
                history_list = list(st.session_state.detected_plates_history)
                history_html = "<div style='background: white; padding: 15px; border-radius: 8px;'>"
                for i, plate in enumerate(history_list, 1):
                    history_html += f"<p><strong>{i}.</strong> <span class='plate-number'>{plate}</span></p>"
                history_html += f"<p><strong>Total unique plates:</strong> {len(history_list)}</p>"
                history_html += "</div>"
                
                st.markdown(history_html, unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        # Auto-refresh for continuous capture
        time.sleep(1)
        st.rerun()

def display_results():
    """Display processing results"""
    if st.session_state.processing_complete and st.session_state.results_df is not None:
        df = st.session_state.results_df
        
        st.markdown("<h3 style='color: #333;'>📊 Processing Results</h3>", unsafe_allow_html=True)
        
        # Summary stats in styled cards
        col_stat1, col_stat2, col_stat3, col_stat4 = st.columns(4)
        
        with col_stat1:
            unique_plates = len(df['license_number'].unique()) if 'license_number' in df.columns else 0
            st.markdown(f"""
            <div class="stats-card">
                <p class="metric-label">Unique Plates</p>
                <p class="metric-value">{unique_plates}</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col_stat2:
            st.markdown(f"""
            <div class="stats-card">
                <p class="metric-label">Total Detections</p>
                <p class="metric-value">{len(df)}</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col_stat3:
            detected_count = len(st.session_state.detected_plates) if hasattr(st.session_state, 'detected_plates') else 0
            st.markdown(f"""
            <div class="stats-card">
                <p class="metric-label">Unique Detections</p>
                <p class="metric-value">{detected_count}</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col_stat4:
            if st.session_state.processing_stats:
                avg_fps = st.session_state.processing_stats.get('avg_fps', 0)
                st.markdown(f"""
                <div class="stats-card">
                    <p class="metric-label">Processing Speed</p>
                    <p class="metric-value">{avg_fps:.1f} fps</p>
                </div>
                """, unsafe_allow_html=True)
        
        # Display detected plates
        if 'license_number' in df.columns:
            st.markdown("<h4 style='color: #333;'>📝 Detected License Plates</h4>", unsafe_allow_html=True)
            
            unique_plates_df = df.groupby('car_id').agg({
                'license_number': 'first',
                'license_number_score': 'max',
                'frame_nmr': 'count'
            }).reset_index()
            
            unique_plates_df.columns = ['Car ID', 'License Plate', 'Confidence Score', 'Detections']
            unique_plates_df['Confidence Score'] = unique_plates_df['Confidence Score'].apply(
                lambda x: f"{x:.1%}"
            )
            
            # Style the dataframe
            st.dataframe(unique_plates_df, use_container_width=True)
        
        # Download buttons
        st.markdown("<h4 style='color: #333;'>💾 Download Results</h4>", unsafe_allow_html=True)
        col_dl1, col_dl2, col_dl3 = st.columns(3)
        
        with col_dl1:
            csv = st.session_state.results_df.to_csv(index=False)
            st.download_button(
                label="📥 Download CSV",
                data=csv,
                file_name="alpr_results.csv",
                mime="text/csv",
                use_container_width=True
            )
        
        with col_dl2:
            if st.session_state.output_video:
                with open(st.session_state.output_video, 'rb') as f:
                    video_bytes = f.read()
                st.download_button(
                    label="📥 Download Video",
                    data=video_bytes,
                    file_name="processed_video.mp4",
                    mime="video/mp4",
                    use_container_width=True
                )
        
        with col_dl3:
            zip_buffer = python_io.BytesIO()
            with zipfile.ZipFile(zip_buffer, 'w') as zip_file:
                zip_file.writestr('results.csv', csv)
                if st.session_state.output_video:
                    with open(st.session_state.output_video, 'rb') as f:
                        zip_file.writestr('processed_video.mp4', f.read())
            
            st.download_button(
                label="📦 Download All (ZIP)",
                data=zip_buffer.getvalue(),
                file_name="alpr_results.zip",
                mime="application/zip",
                use_container_width=True
            )
    
    # Footer
    st.markdown('<div class="footer">Built with Streamlit • YOLOv8 • PaddleOCR</div>', unsafe_allow_html=True)

if __name__ == "__main__":
    main()







# import streamlit as st
# import cv2
# import numpy as np
# import tempfile
# import os
# from pathlib import Path
# import time
# import pandas as pd
# from PIL import Image
# import io as python_io
# from datetime import datetime
# import traceback

# from ultralytics import YOLO
# from sort.sort import Sort
# from util import get_car, read_license_plate, write_csv

# # ─────────────────────────────────────────────
# # PAGE CONFIG
# # ─────────────────────────────────────────────
# st.set_page_config(
#     page_title="ALPR – License Plate Recognition",
#     page_icon="🚗",
#     layout="wide",
#     initial_sidebar_state="expanded",
# )

# st.markdown("""
# <style>
# .stApp { background-color: #f0f2f6; }
# section[data-testid="stSidebar"] { background-color: #1e1e2f !important; }
# section[data-testid="stSidebar"] * { color: #ffffff !important; }
# .plate-tag {
#     display: inline-block;
#     background: #667eea;
#     color: white !important;
#     font-family: monospace;
#     font-size: 1.1em;
#     font-weight: bold;
#     padding: 4px 12px;
#     border-radius: 6px;
#     margin: 4px;
# }
# .metric-card {
#     background: white;
#     border-radius: 10px;
#     padding: 16px 20px;
#     box-shadow: 0 2px 6px rgba(0,0,0,.1);
#     text-align: center;
# }
# </style>
# """, unsafe_allow_html=True)

# # ─────────────────────────────────────────────
# # SESSION STATE
# # ─────────────────────────────────────────────
# def init_state():
#     defaults = {
#         "camera_active": False,
#         "detected_plates_history": {},   # plate -> {count, last_conf, first_seen}
#         "tracker": None,                 # persistent Sort instance
#         "frame_count": 0,
#         "session_fps": 0,
#     }
#     for k, v in defaults.items():
#         if k not in st.session_state:
#             st.session_state[k] = v

# init_state()

# # ─────────────────────────────────────────────
# # MODEL LOADING (cached so it only runs once)
# # ─────────────────────────────────────────────
# @st.cache_resource
# def load_models():
#     coco_model = YOLO("yolov8n.pt")
#     lp_model   = YOLO("runs/detect/train/weights/best.pt")
#     vehicle_classes = {2, 3, 5, 7}   # car, motorcycle, bus, truck
#     return coco_model, lp_model, vehicle_classes

# # ─────────────────────────────────────────────
# # CORE DETECTION FUNCTION
# # ─────────────────────────────────────────────
# def detect_plates_on_frame(frame, coco_model, lp_model, vehicle_classes,
#                             tracker, conf_thresh=0.5):
#     """
#     Run vehicle detection + tracking + LP detection on one BGR frame.
#     Returns:
#         annotated_frame (BGR numpy array)
#         results         (list of dicts with plate/confidence info)
#     """
#     annotated = frame.copy()
#     results_out = []

#     # 1. Detect vehicles
#     det = coco_model(frame, verbose=False)[0]
#     veh_boxes = []
#     for *xyxy, score, cls in det.boxes.data.tolist():
#         if int(cls) in vehicle_classes and score >= conf_thresh:
#             veh_boxes.append([*xyxy, score])

#     # 2. Update persistent tracker
#     if veh_boxes:
#         tracked = tracker.update(np.array(veh_boxes))
#     else:
#         tracked = np.empty((0, 5))

#     # Draw tracked vehicles (thin green box)
#     for x1, y1, x2, y2, tid in tracked:
#         cv2.rectangle(annotated, (int(x1), int(y1)), (int(x2), int(y2)),
#                       (50, 205, 50), 2)
#         cv2.putText(annotated, f"ID:{int(tid)}", (int(x1), int(y1) - 6),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.55, (50, 205, 50), 1)

#     # 3. Detect license plates
#     lp_det = lp_model(frame, verbose=False)[0]
#     for lp in lp_det.boxes.data.tolist():
#         lx1, ly1, lx2, ly2, lscore, _ = lp
#         if lscore < conf_thresh:
#             continue

#         # Draw raw LP box (blue)
#         cv2.rectangle(annotated, (int(lx1), int(ly1)), (int(lx2), int(ly2)),
#                       (255, 100, 0), 2)

#         # 4. Associate LP with nearest tracked vehicle
#         xc1, yc1, xc2, yc2, car_id = get_car(lp, tracked)
#         if car_id == -1:
#             # No vehicle match – still try to read the plate
#             pass

#         # 5. Crop and pre-process plate region
#         lp_crop = frame[int(ly1):int(ly2), int(lx1):int(lx2)]
#         if lp_crop.size == 0:
#             continue

#         gray   = cv2.cvtColor(lp_crop, cv2.COLOR_BGR2GRAY)
#         # Try both normal and inverted threshold; pick the one with a reading
#         _, thresh_inv = cv2.threshold(gray, 64, 255, cv2.THRESH_BINARY_INV)
#         _, thresh_nor = cv2.threshold(gray, 64, 255, cv2.THRESH_BINARY)

#         plate_text, plate_conf = None, 0.0
#         for thresh_img in [thresh_inv, thresh_nor]:
#             img_color = cv2.cvtColor(thresh_img, cv2.COLOR_GRAY2BGR)
#             t, c = read_license_plate(img_color)
#             if t is not None and c > plate_conf:
#                 plate_text, plate_conf = t, c

#         if plate_text is None or plate_conf < 0.3:
#             # Still draw a "detected but unread" marker
#             cv2.putText(annotated, "?? unread", (int(lx1), int(ly1) - 10),
#                         cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 140, 255), 2)
#             continue

#         # 6. Annotate frame
#         label = f"{plate_text}  {plate_conf:.0%}"
#         (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.75, 2)
#         cv2.rectangle(annotated,
#                       (int(lx1), int(ly1) - th - 14),
#                       (int(lx1) + tw + 6, int(ly1)),
#                       (0, 0, 0), -1)
#         cv2.putText(annotated, label, (int(lx1) + 3, int(ly1) - 6),
#                     cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 255, 80), 2)

#         # Highlight vehicle box in red when plate is read
#         if car_id != -1:
#             cv2.rectangle(annotated,
#                           (int(xc1), int(yc1)), (int(xc2), int(yc2)),
#                           (0, 0, 255), 3)

#         results_out.append({
#             "plate": plate_text,
#             "confidence": plate_conf,
#             "car_id": int(car_id) if car_id != -1 else None,
#         })

#     return annotated, results_out


# # ─────────────────────────────────────────────
# # LIVE CAMERA MODE
# # ─────────────────────────────────────────────
# def live_camera_mode(conf_thresh, process_every):
#     st.markdown("### 🎥 Live Camera Feed")

#     coco_model, lp_model, vehicle_classes = load_models()

#     # Controls
#     col1, col2, col3, col4 = st.columns(4)
#     with col1:
#         cam_id = st.number_input("Camera index", 0, 10, 0, step=1)
#     with col2:
#         if st.button("▶ START", type="primary", use_container_width=True):
#             st.session_state.camera_active = True
#             st.session_state.tracker = Sort(max_age=30, min_hits=2, iou_threshold=0.3)
#             st.session_state.frame_count = 0
#     with col3:
#         if st.button("⏹ STOP", use_container_width=True):
#             st.session_state.camera_active = False
#     with col4:
#         if st.button("🗑 Clear History", use_container_width=True):
#             st.session_state.detected_plates_history.clear()

#     # Placeholders
#     vid_ph    = st.empty()
#     stats_ph  = st.empty()
#     history_ph = st.empty()

#     if not st.session_state.camera_active:
#         vid_ph.info("Press ▶ START to begin live detection.")
#         return

#     cap = cv2.VideoCapture(int(cam_id))
#     cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
#     cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
#     cap.set(cv2.CAP_PROP_FPS, 30)
#     cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

#     if not cap.isOpened():
#         st.error(f"❌ Cannot open camera {cam_id}. Is it connected and free?")
#         st.session_state.camera_active = False
#         return

#     tracker = st.session_state.tracker
#     t0 = time.time()
#     fps_frames = 0
#     fps_val = 0

#     try:
#         while st.session_state.camera_active:
#             ret, frame = cap.read()
#             if not ret:
#                 st.warning("⚠️ Frame grab failed – retrying…")
#                 time.sleep(0.05)
#                 continue

#             st.session_state.frame_count += 1
#             fps_frames += 1
#             elapsed = time.time() - t0
#             if elapsed >= 1.0:
#                 fps_val = fps_frames / elapsed
#                 fps_frames = 0
#                 t0 = time.time()

#             # Only run inference every N frames to keep UI responsive
#             if st.session_state.frame_count % process_every == 0:
#                 annotated, detections = detect_plates_on_frame(
#                     frame, coco_model, lp_model, vehicle_classes,
#                     tracker, conf_thresh
#                 )

#                 # Update history
#                 for d in detections:
#                     p = d["plate"]
#                     if p not in st.session_state.detected_plates_history:
#                         st.session_state.detected_plates_history[p] = {
#                             "count": 0,
#                             "best_conf": 0.0,
#                             "first_seen": datetime.now().strftime("%H:%M:%S"),
#                         }
#                     entry = st.session_state.detected_plates_history[p]
#                     entry["count"] += 1
#                     entry["best_conf"] = max(entry["best_conf"], d["confidence"])
#             else:
#                 annotated = frame
#                 detections = []

#             # Overlay FPS
#             cv2.putText(annotated, f"FPS: {fps_val:.1f}",
#                         (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
#             cv2.putText(annotated, f"Frame: {st.session_state.frame_count}",
#                         (10, 56), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (200, 200, 200), 1)

#             # Display
#             rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
#             vid_ph.image(rgb, channels="RGB", use_container_width=True)

#             # Stats panel
#             now_dets = len(detections)
#             total_unique = len(st.session_state.detected_plates_history)
#             stats_md = (
#                 f"**FPS:** {fps_val:.1f} &nbsp;|&nbsp; "
#                 f"**Frame:** {st.session_state.frame_count} &nbsp;|&nbsp; "
#                 f"**In frame:** {now_dets} plate(s) &nbsp;|&nbsp; "
#                 f"**Unique total:** {total_unique}"
#             )
#             if detections:
#                 plates_html = " ".join(
#                     f"<span class='plate-tag'>{d['plate']} ({d['confidence']:.0%})</span>"
#                     for d in detections
#                 )
#                 stats_md += f"\n\n{plates_html}"
#             stats_ph.markdown(stats_md, unsafe_allow_html=True)

#             # History panel
#             if st.session_state.detected_plates_history:
#                 rows = []
#                 for plate, info in sorted(
#                     st.session_state.detected_plates_history.items(),
#                     key=lambda x: -x[1]["best_conf"]
#                 ):
#                     rows.append({
#                         "Plate": plate,
#                         "Best Confidence": f"{info['best_conf']:.0%}",
#                         "Seen Count": info["count"],
#                         "First Seen": info["first_seen"],
#                     })
#                 history_ph.dataframe(
#                     pd.DataFrame(rows),
#                     use_container_width=True,
#                     hide_index=True,
#                 )

#             # Tiny sleep to yield control and keep Streamlit alive
#             time.sleep(0.001)

#     except Exception as e:
#         st.error(f"Error: {e}")
#         if st.session_state.get("debug_mode"):
#             st.code(traceback.format_exc())
#     finally:
#         cap.release()
#         cv2.destroyAllWindows()
#         st.session_state.camera_active = False


# # ─────────────────────────────────────────────
# # VIDEO FILE MODE
# # ─────────────────────────────────────────────
# def video_file_mode(conf_thresh, process_every):
#     st.markdown("### 📁 Upload Video File")
#     uploaded = st.file_uploader("Upload a video", type=["mp4", "avi", "mov", "mkv"])
#     if not uploaded:
#         return

#     coco_model, lp_model, vehicle_classes = load_models()
#     tracker = Sort(max_age=30, min_hits=2, iou_threshold=0.3)

#     with tempfile.NamedTemporaryFile(delete=False, suffix=Path(uploaded.name).suffix) as tmp:
#         tmp.write(uploaded.read())
#         tmp_path = tmp.name

#     cap = cv2.VideoCapture(tmp_path)
#     total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
#     fps_vid = cap.get(cv2.CAP_PROP_FPS) or 25

#     progress = st.progress(0, text="Processing video…")
#     vid_ph   = st.empty()
#     log_ph   = st.empty()

#     all_results = []
#     frame_idx   = 0

#     while True:
#         ret, frame = cap.read()
#         if not ret:
#             break
#         frame_idx += 1

#         if frame_idx % process_every == 0:
#             annotated, detections = detect_plates_on_frame(
#                 frame, coco_model, lp_model, vehicle_classes,
#                 tracker, conf_thresh
#             )
#             for d in detections:
#                 d["frame"] = frame_idx
#                 all_results.append(d)
#         else:
#             annotated = frame

#         rgb = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
#         vid_ph.image(rgb, channels="RGB", use_container_width=True)

#         pct = frame_idx / max(total_frames, 1)
#         progress.progress(min(pct, 1.0), text=f"Frame {frame_idx}/{total_frames}")

#     cap.release()
#     os.unlink(tmp_path)
#     progress.progress(1.0, text="✅ Done!")

#     if all_results:
#         st.success(f"Found {len(all_results)} plate reading(s).")
#         df = pd.DataFrame(all_results)
#         st.dataframe(df, use_container_width=True, hide_index=True)

#         csv = df.to_csv(index=False).encode()
#         st.download_button("📥 Download CSV", csv, "plates.csv", "text/csv")
#     else:
#         st.warning("No plates detected. Try lowering the confidence threshold.")


# # ─────────────────────────────────────────────
# # PHOTO MODE
# # ─────────────────────────────────────────────
# def photo_mode(conf_thresh):
#     st.markdown("### 📸 Single Image Detection")

#     source = st.radio("Image source", ["Upload file", "Webcam snapshot"], horizontal=True)
#     img_pil = None

#     if source == "Upload file":
#         f = st.file_uploader("Upload an image", type=["jpg", "jpeg", "png", "bmp"])
#         if f:
#             img_pil = Image.open(f).convert("RGB")
#     else:
#         snap = st.camera_input("Take a photo")
#         if snap:
#             img_pil = Image.open(snap).convert("RGB")

#     if img_pil is None:
#         return

#     coco_model, lp_model, vehicle_classes = load_models()
#     tracker = Sort(max_age=1, min_hits=1, iou_threshold=0.3)

#     frame_bgr = cv2.cvtColor(np.array(img_pil), cv2.COLOR_RGB2BGR)
#     annotated, detections = detect_plates_on_frame(
#         frame_bgr, coco_model, lp_model, vehicle_classes, tracker, conf_thresh
#     )

#     col1, col2 = st.columns(2)
#     with col1:
#         st.image(img_pil, caption="Original", use_container_width=True)
#     with col2:
#         st.image(cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB),
#                  caption="Detected", use_container_width=True)

#     if detections:
#         st.success(f"✅ {len(detections)} plate(s) found:")
#         for d in detections:
#             st.markdown(
#                 f"<span class='plate-tag'>{d['plate']}</span> — "
#                 f"confidence: **{d['confidence']:.1%}**",
#                 unsafe_allow_html=True,
#             )
#     else:
#         st.warning("No plates detected. Try a clearer image or lower the confidence threshold.")


# # ─────────────────────────────────────────────
# # MAIN
# # ─────────────────────────────────────────────
# def main():
#     st.markdown("""
#     <div style="background:linear-gradient(135deg,#667eea,#764ba2);
#                 padding:22px 28px;border-radius:12px;margin-bottom:24px;">
#       <h1 style="color:white;margin:0;">🚗 Automatic License Plate Recognition</h1>
#       <p style="color:#ddd;margin:6px 0 0;">Real-time detection · Video analysis · Single image</p>
#     </div>
#     """, unsafe_allow_html=True)

#     with st.sidebar:
#         st.markdown("## ⚙️ Settings")

#         mode = st.radio(
#             "Mode",
#             ["🎥 Live Camera", "📁 Upload Video", "📸 Photo"],
#             label_visibility="collapsed",
#         )

#         st.markdown("---")
#         conf_thresh = st.slider("Confidence threshold", 0.1, 1.0, 0.5, 0.05)
#         process_every = st.slider(
#             "Process every N frames",
#             1, 10, 2,
#             help="Higher = less CPU, lower latency trade-off",
#         )
#         st.session_state.debug_mode = st.checkbox("🔧 Debug mode")

#         st.markdown("---")
#         with st.expander("ℹ️ About"):
#             st.markdown("""
#             **Technologies**
#             - YOLOv8 — vehicle & LP detection
#             - SORT — multi-object tracking
#             - PaddleOCR / EasyOCR — text recognition

#             **Tips**
#             - Lower threshold if plates are missed
#             - Increase N-frame skip if CPU is overloaded
#             - Ensure good lighting for best OCR results
#             """)

#     if mode == "🎥 Live Camera":
#         live_camera_mode(conf_thresh, process_every)
#     elif mode == "📁 Upload Video":
#         video_file_mode(conf_thresh, process_every)
#     elif mode == "📸 Photo":
#         photo_mode(conf_thresh)


# if __name__ == "__main__":
#     main()