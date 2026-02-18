from datetime import datetime

import requests
from bs4 import BeautifulSoup
from pony import orm

from helpers import save_html

# Title: Save Product Prices with Python

"""
IMPORTANT. this is a basic example for beginners and as it is it will be quite brittle. To improve
I recommend users add some error handling for expected errors, like site unavailable, data missing
from element selectors, along with some basic logging. These things are not included in this version
to keep the level of entry as low as possible.
"""

# Set up the Database and define the model
db = orm.Database()
db.bind(provider='sqlite', filename='database.sqlite', create_db=True)


class Price(db.Entity):
    name = orm.Required(str)
    price = orm.Required(float)
    date_created = orm.Required(datetime)


# creates the table
db.generate_mapping(create_tables=True)


# web scraping functions
# my thoughts are that this could all be saved in a CMS(or even a google sheet?whatever is easiest), 
# and from there we keep track of product pages on sites we have affiliations with, the target css class(es) etc

# how to handle different colors / variations of the same model on the same page? this will probs need to use the more advanced version I saw on the adidas demo...

def tredz(session, headers):
    url = "https://www.tredz.co.uk/.Giant-Trance-X-2-Mountain-Bike-2025-Trail-Full-Suspension-MTB_282030.htm?variations=colour:Aged%20Denim"
    resp = session.get(url, headers=headers)
    soup = BeautifulSoup(resp.text, "html.parser")
    print(soup)
    # save_html(resp, "tredz.html")
    data = (
        "tredz",
        float(soup.select_one("stock-status-notification-message").next_sibling.select_one("sr-only").next_sibling.text),
    )
    return data


# def anotherBikeSite(session, headers):
#     url = "https://www.amazon.co.uk/Shure-SM7B-Microphone/dp/B0002E4Z8M"
#     resp = session.get(url, headers=headers)
#     soup = BeautifulSoup(resp.text, "html.parser")
#     data = (
#         "amazon",
#         float(soup.select_one("div.a-box-group span.a-offscreen").text.replace("£", "")),
#     )
#     return data



def export_data_to_csv():
    data = Price.select_by_sql("SELECT * FROM Price")
    for d in data:
        print(d)


# main function to run everything
def main():
    # set user agent header
    headers = {
        'User-Agent': 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/103.0.5060.134 '
                      'Safari/537.36'}
    # use a session
    s = requests.Session()
    # run each of our functions storing in a list
    data = [
        (tredz(s, headers)),
        # (amazon(s, headers)),
    ]
    print(data)
    # loop through the data to save to the sqlite db
    with orm.db_session:
        for item in data:
            Price(name=item[0], price=item[1], date_created=datetime.now())
        export_data_to_csv()


if __name__ == '__main__':
    main()