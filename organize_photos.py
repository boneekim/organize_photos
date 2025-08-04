
import os
import shutil
from datetime import datetime
from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS
from geopy.geocoders import Nominatim

# Initialize the geolocator
geolocator = Nominatim(user_agent="photo_organizer")

def get_exif_data(image_path):
    """Extracts EXIF data from an image file."""
    try:
        image = Image.open(image_path)
        exif_data = image._getexif()
        if exif_data is not None:
            decoded_exif = {}
            for tag, value in exif_data.items():
                tag_name = TAGS.get(tag, tag)
                if tag_name == "GPSInfo":
                    gps_data = {}
                    for gps_tag in value:
                        sub_tag_name = GPSTAGS.get(gps_tag, gps_tag)
                        gps_data[sub_tag_name] = value[gps_tag]
                    decoded_exif[tag_name] = gps_data
                else:
                    decoded_exif[tag_name] = value
            return decoded_exif
    except Exception as e:
        print(f"Error reading EXIF data from {image_path}: {e}")
    return None

def get_decimal_from_dms(dms, ref):
    """Converts GPS coordinates from DMS (degrees, minutes, seconds) to decimal."""
    degrees = dms[0]
    minutes = dms[1] / 60.0
    seconds = dms[2] / 3600.0

    decimal = degrees + minutes + seconds
    if ref in ['S', 'W']:
        decimal = -decimal
    return decimal

def get_location_from_gps(gps_info):
    """Retrieves a location name from GPS coordinates."""
    try:
        lat = get_decimal_from_dms(gps_info['GPSLatitude'], gps_info['GPSLatitudeRef'])
        lon = get_decimal_from_dms(gps_info['GPSLongitude'], gps_info['GPSLongitudeRef'])
        location = geolocator.reverse((lat, lon), exactly_one=True)
        if location and location.raw.get('address'):
            address = location.raw['address']
            # Prioritize city, then town, then village
            city = address.get('city', address.get('town', address.get('village')))
            if city:
                return city
    except Exception as e:
        print(f"Error getting location from GPS data: {e}")
    return None


def organize_photos(source_dir, output_dir):
    """Organizes photos from a source directory into a new output directory."""
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    duplicate_folder = os.path.join(output_dir, "파일명같음")
    if not os.path.exists(duplicate_folder):
        os.makedirs(duplicate_folder)

    for filename in os.listdir(source_dir):
        source_path = os.path.join(source_dir, filename)
        if not os.path.isfile(source_path):
            continue

        exif_data = get_exif_data(source_path)
        
        taken_date = None
        location_name = None
        year_folder = None

        if exif_data:
            # 1. Get Taken Date
            if 'DateTimeOriginal' in exif_data:
                try:
                    taken_date = datetime.strptime(exif_data['DateTimeOriginal'], '%Y:%m:%d %H:%M:%S')
                except (ValueError, TypeError):
                    taken_date = None
            
            # 2. Get Location
            if 'GPSInfo' in exif_data:
                location_name = get_location_from_gps(exif_data['GPSInfo'])

        # 3. Determine Destination Folder
        dest_folder = None
        if taken_date and location_name:
            folder_name = f"{taken_date.strftime('%y-%m')} {location_name}"
            dest_folder = os.path.join(output_dir, folder_name)
        elif taken_date:
            folder_name = taken_date.strftime('%y-%m')
            dest_folder = os.path.join(output_dir, folder_name)
        else:
            # Fallback to year folder if date is missing
            if taken_date:
                year_folder = str(taken_date.year)
            else: # If no date information is available at all
                year_folder = "unknown_date"
            dest_folder = os.path.join(output_dir, year_folder)


        if not os.path.exists(dest_folder):
            os.makedirs(dest_folder)

        # 4. Move and Handle Duplicates
        dest_path = os.path.join(dest_folder, filename)
        if os.path.exists(dest_path):
            shutil.move(source_path, os.path.join(duplicate_folder, filename))
        else:
            shutil.copy2(source_path, dest_path) # Use copy2 to preserve metadata


import tkinter as tk
from tkinter import filedialog

def select_directory(title):
    """Opens a dialog to select a directory."""
    root = tk.Tk()
    root.withdraw()  # Hide the main window
    folder_path = filedialog.askdirectory(title=title)
    return folder_path

if __name__ == '__main__':
    print("사진 정리 프로그램을 시작합니다.")

    # 1. 원본 사진 폴더 선택
    source_directory = select_directory("사진 원본 폴더를 선택하세요")
    if not source_directory:
        print("원본 폴더를 선택하지 않았습니다. 프로그램을 종료합니다.")
    else:
        print(f"선택된 원본 폴더: {source_directory}")

        # 2. 정리된 사진을 저장할 폴더 선택
        output_directory = select_directory("정리된 사진을 저장할 폴더를 선택하세요")
        if not output_directory:
            print("저장 폴더를 선택하지 않았습니다. 프로그램을 종료합니다.")
        else:
            print(f"선택된 저장 폴더: {output_directory}")
            
            # 3. 사진 정리 실행
            try:
                organize_photos(source_directory, output_directory)
                print("\n사진 정리가 성공적으로 완료되었습니다!")
            except Exception as e:
                print(f"\n오류가 발생했습니다: {e}")
