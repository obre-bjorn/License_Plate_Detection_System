
import string
import easyocr
import re

from paddleocr import PaddleOCR



easy_OCR_reader = easyocr.Reader(['en'], gpu=False, verbose=False)


paddle_OCR_reader = PaddleOCR(
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False, 
    lang='en'
)


dict_char_to_int = {'O': '0',
                    'I': '1',
                    'J': '3',
                    'A': '4',
                    'G': '6',
                    'S': '5'}

dict_int_to_char = {'0': 'O',
                    '1': 'I',
                    '3': 'J',
                    '4': 'A',
                    '6': 'G',
                    '5': 'S'}



def write_csv(results, output_path):
    """
    Write the results to a CSV file.

    Args:
        results (dict): Dictionary containing the results.
        output_path (str): Path to the output CSV file.
    """
    with open(output_path, 'w') as f:
        f.write('{},{},{},{},{},{},{}\n'.format('frame_nmr', 'car_id', 'car_bbox',
                                                'license_plate_bbox', 'license_plate_bbox_score', 'license_number',
                                                'license_number_score'))

        for frame_nmr in results.keys():
            for car_id in results[frame_nmr].keys():
                print(results[frame_nmr][car_id])
                if 'car' in results[frame_nmr][car_id].keys() and \
                   'license_plate' in results[frame_nmr][car_id].keys() and \
                   'text' in results[frame_nmr][car_id]['license_plate'].keys():
                    f.write('{},{},{},{},{},{},{}\n'.format(frame_nmr,
                                                            car_id,
                                                            '[{} {} {} {}]'.format(
                                                                results[frame_nmr][car_id]['car']['bbox'][0],
                                                                results[frame_nmr][car_id]['car']['bbox'][1],
                                                                results[frame_nmr][car_id]['car']['bbox'][2],
                                                                results[frame_nmr][car_id]['car']['bbox'][3]),
                                                            '[{} {} {} {}]'.format(
                                                                results[frame_nmr][car_id]['license_plate']['bbox'][0],
                                                                results[frame_nmr][car_id]['license_plate']['bbox'][1],
                                                                results[frame_nmr][car_id]['license_plate']['bbox'][2],
                                                                results[frame_nmr][car_id]['license_plate']['bbox'][3]),
                                                            results[frame_nmr][car_id]['license_plate']['bbox_score'],
                                                            results[frame_nmr][car_id]['license_plate']['text'],
                                                            results[frame_nmr][car_id]['license_plate']['text_score'])
                            )
        f.close()



def get_car(license_plate, tracked_ids):

    x1, y1, x2, y2, score, class_id = license_plate

    foundIt = False
    for j in range(len(tracked_ids)):
        xcar1, ycar1, xcar2, ycar2, car_id = tracked_ids[j]

        if x1 > xcar1 and y1 > ycar1 and x2 < xcar2 and y2 < ycar2:
            car_indx = j
            foundIt = True
            break

    if foundIt:
        return tracked_ids[car_indx]

    return -1, -1, -1, -1, -1


def license_complies_format(text):
    """
    Check if the license plate text complies with the standard Kenyan format (e.g., KAA123A).

    Args:
        text (str): License plate text.

    Returns:
        bool: True if the license plate complies with the Kenyan format, False otherwise.
    """
    text = text.replace(" ", "").replace("-", "").upper()

    if len(text) != 7:
        return False

    # Kenyan format: L L L D D D L
    # 0-2 -> letters, 3-5 -> digits, 6 -> letter

    # Check first 3 positions are letters or OCR equivalents
    if not all(ch in string.ascii_uppercase or ch in dict_int_to_char.keys() for ch in text[:3]):
        return False

    # Check next 3 positions are digits or OCR equivalents
    if not all(ch in "0123456789" or ch in dict_char_to_int.keys() for ch in text[3:6]):
        return False

    # Last position must be a letter or OCR equivalent
    if not (text[6] in string.ascii_uppercase or text[6] in dict_int_to_char.keys()):
        return False

    # Must start with 'K' or an OCR variant (e.g. 'X' misread)
    if text[0] != 'K':
        return False

    return True

def format_license(text):
    """
    Format and clean a Kenyan license plate string (e.g. from OCR output).
    Converts commonly misread OCR characters using mapping dictionaries.

    Kenyan format: KAA123A
        0–2 : letters
        3–5 : digits
        6   : letter
    """
    text = text.replace(" ", "").replace("-", "").upper()

    if len(text) != 7:
        return text  # return unchanged if not 7 characters

    license_plate_ = ''
    for i, ch in enumerate(text):
        # For letters (positions 0–2, 6)
        if i in [0, 1, 2, 6]:
            if ch in dict_int_to_char:
                license_plate_ += dict_int_to_char[ch]  # e.g. "0" -> "O"
            else:
                license_plate_ += ch
        # For digits (positions 3–5)
        elif i in [3, 4, 5]:
            if ch in dict_char_to_int:
                license_plate_ += dict_char_to_int[ch]  # e.g. "O" -> "0"
            else:
                license_plate_ += ch
    return license_plate_




def read_license_plate(license_plate_crop_thresh):


    #EasyOCR model Test
    
    # easyOCR_detections = reader.readtext(license_plate_crop_thresh)


    
    #PaddleOCR model Test

    result = paddle_OCR_reader.predict(license_plate_crop_thresh)


    # Handle both single dict and list-of-dicts return types
    if isinstance(result, list):
        if len(result) == 0:
            return None, None
        result = result[0]  # get the first result dict

    rec_texts = result.get('rec_texts', [])
    rec_scores = result.get('rec_scores', [])

    if not rec_texts or not rec_scores:
        return None, None

    for text, score in zip(rec_texts, rec_scores):
        text = text.upper().replace(' ', '')

        if license_complies_format(text):
            return format_license(text), float(score)


        #EasyOCR part

        # bbox, text, score = detection

        # text = text.upper().replace(' ', '')

        # if license_complies_format(text):
        #     return format_license(text), score

    return None, None



print(license_complies_format("KAS 746T"))   