from paddleocr import PaddleOCR


ocr = PaddleOCR(
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=False, 
    lang='en')  # need to run only once to load model into memory


result = ocr.predict(input="./lic_crop.png")


for res in result:
    res.print()
    res.save_to_img("paddle_out.png")
    res.save_to_json("paddle_out.json")